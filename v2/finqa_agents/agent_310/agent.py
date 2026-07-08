import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_compensation_plans,
    get_opening_non_vested_balance,
    get_yearly_event_total,
    get_reserved_shares,
    compute_percentage,
)

###############################################################################
# Wrap helper functions in smolagents Tool objects
###############################################################################

@_make_tool
def list_compensation_plans_tool() -> List[str]:
    """Return the names of all equity-based compensation plans in the database."""

    return list_compensation_plans()


@_make_tool
def get_opening_non_vested_balance_tool(plan_name: str, year: int) -> int:
    """Return the opening non-vested share balance for a plan.

    Args:
        plan_name: The exact name of the compensation plan.
        year: Calendar year whose opening balance is requested (balance at *end* of the prior year).

    Returns:
        Number of non-vested shares at the start of the given year.
    """

    return get_opening_non_vested_balance(plan_name, year)


@_make_tool
def get_yearly_event_total_tool(plan_name: str, year: int, event_type: str) -> int:
    """Aggregate the shares for a specific event type within a calendar year.

    Args:
        plan_name: Exact plan name.
        year: Calendar year of interest (e.g., 2006).
        event_type: One of ``grant``, ``vest``, ``forfeit`` (or any code stored).

    Returns:
        Total shares (integer) for the requested event type in the given year.
    """

    return get_yearly_event_total(plan_name, year, event_type)


@_make_tool
def get_reserved_shares_tool(plan_name: str, as_of_date: str) -> int:
    """Return the shares reserved for future issuance under a plan.

    Args:
        plan_name: Exact compensation plan name.
        as_of_date: ISO date string (YYYY-MM-DD) – balance is taken as of, or latest before, this date.

    Returns:
        Shares reserved for future issuance.
    """

    return get_reserved_shares(plan_name, as_of_date)


@_make_tool
def compute_percentage_tool(part: int, whole: int, precision: int = 1) -> str:
    """Utility: compute ``part / whole × 100`` and format as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator (must be non-zero).
        precision: Number of decimal places to round to (default 1).

    Returns:
        Percentage string such as ``"2.5%"``.
    """

    return compute_percentage(part, whole, precision)


###############################################################################
# Helper to assemble the ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the domain tools."""

    tools = [
        list_compensation_plans_tool,
        get_opening_non_vested_balance_tool,
        get_yearly_event_total_tool,
        get_reserved_shares_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean – full trace saved separately
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main():  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Run the restricted-stock reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL override for the API")
    parser.add_argument("--output", required=True, help="Path to write the agent's final plain-text answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,  # chat messages including tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()