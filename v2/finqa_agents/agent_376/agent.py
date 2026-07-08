import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_obligation_types,
    list_years_with_balance,
    get_december31_balance,
    get_june30_balance,
    average,
)

# ---------------------------------------------------------------------------
# Tool wrappers – expose Python call-ables to the LLM via the function-calling
# interface implemented in *smolagents*.
# ---------------------------------------------------------------------------


@make_tool
def search_obligation_types_tool(keyword: str) -> List[Dict[str, str]]:  # noqa: D401
    """Return obligation categories whose *display_name* contains *keyword*.

    Args:
        keyword: Free-text search term (e.g. "commercial mortgage").
    Returns:
        A list of dictionaries, each with keys ``code`` and ``display_name``.
    """
    return search_obligation_types(keyword)


@make_tool
def list_years_with_balance_tool(code: str) -> List[int]:
    """List years for which any balance record exists for the obligation ``code``.

    Args:
        code: Obligation code such as "CMRO".
    Returns:
        List of integer years in *descending* order.
    """
    return list_years_with_balance(code)


@make_tool
def get_december31_balance_tool(code: str, year: int) -> float:  # noqa: D401
    """Return the December-31 balance (in millions) for ``code`` and ``year``.

    Args:
        code: Obligation code (e.g. "CMRO").
        year: Four-digit calendar year (e.g. 2014).
    Returns:
        Balance in millions of USD.
    """
    return get_december31_balance(code, year)


@make_tool
def get_june30_balance_tool(code: str, year: int) -> float:
    """Return the June-30 balance (in millions) for ``code`` and ``year``.

    Provided mostly as a distraction – it is *not required* for the optimal
    solution but demonstrates the presence of extra, potentially confusing
    tools.

    Args:
        code: Obligation code (e.g. "CMRO").
        year: Four-digit calendar year.
    Returns:
        Balance in millions of USD for 30-June of the specified year.
    """
    return get_june30_balance(code, year)


@make_tool
def average_tool(numbers: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of ``numbers``.

    Args:
        numbers: List of numeric values.
    Returns:
        The average of all provided numbers.
    """
    return average(numbers)


# ---------------------------------------------------------------------------
# Helper – assemble the *ToolCallingAgent*
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the LLM-powered agent wired to the tools above."""

    tool_objects = [
        search_obligation_types_tool,
        list_years_with_balance_tool,
        get_december31_balance_tool,
        get_june30_balance_tool,  # included for completeness / noise
        average_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent on the supplied system prompt
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store full agent result (reasoning + tool calls)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "assistant_output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
