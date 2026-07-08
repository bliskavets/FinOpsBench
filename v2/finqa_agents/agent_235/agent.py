"""Agent entry point for the synthetic valuation-allowance environment.

This revision fixes the type-annotation error raised by *smolagents* (each
`@tool`-decorated function **must** declare a return-type hint).  Only the four
relevant tools are exposed; all formerly imported, unrelated dummy helpers have
been removed to avoid import errors.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports (available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment must provide it
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions – implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_beginning_valuation_allowance_balance,
    get_valuation_allowance_movements,
    get_total_valuation_allowance_movements,
    craft_change_phrase,
)

# ==========================================================================
# 1. Wrap helpers with @tool so that the LLM can invoke them dynamically
#    *** EVERY FUNCTION NOW HAS A RETURN-TYPE HINT ***
# ==========================================================================


@make_tool
def get_beginning_valuation_allowance_balance_tool(year: int) -> int:
    """Return the opening valuation-allowance balance for *year*.

    Args:
        year: Four-digit fiscal year (e.g., 2013).

    Returns:
        Signed integer (thousands of USD) representing the beginning balance.
    """
    return get_beginning_valuation_allowance_balance(year)


@make_tool
def get_valuation_allowance_movements_tool(year: int) -> List[Tuple[str, int]]:
    """Return all intra-year valuation-allowance movements for *year*.

    Args:
        year: Fiscal year, e.g. 2014.

    Returns:
        A list of ``(movement_type, amount_thousands)`` tuples.
    """
    return get_valuation_allowance_movements(year)


@make_tool
def get_total_valuation_allowance_movements_tool(year: int) -> int:
    """Return the aggregate of all valuation-allowance movements for *year*.

    Args:
        year: Four-digit fiscal year (e.g., 2015).

    Returns:
        Signed integer (thousands of USD) equal to the sum of all movements.
    """
    return get_total_valuation_allowance_movements(year)


@make_tool
def craft_change_phrase_tool(delta: int) -> str:
    """Convert *delta* into the human-readable phrase required by the task.

    Args:
        delta: Signed integer (thousands of USD); positive → increase, negative
               → decrease.

    Returns:
        Phrase like "increased $ 24,641 thousand".
    """
    return craft_change_phrase(delta)


# ==========================================================================
# 2. Helper to build the ToolCallingAgent wired to the four tools above
# ==========================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        get_beginning_valuation_allowance_balance_tool,
        get_valuation_allowance_movements_tool,
        get_total_valuation_allowance_movements_tool,
        craft_change_phrase_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,          # more than enough for this task
        verbosity_level=10,    # include reasoning trace for debugging
        return_full_result=True,
    )


# ==========================================================================
# 3. CLI entry-point
# ==========================================================================

def main() -> None:  # noqa: D401 – imperative name is fine
    parser = argparse.ArgumentParser(description="Run the valuation-allowance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning/tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (uses env var if omitted)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (for proxies/Azure)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        # Convert message objects to dicts when possible for easier debugging
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
