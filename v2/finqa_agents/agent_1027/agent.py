import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_quarterly_msr_data,
    list_quarters_available_for_year,
    get_quarterly_msr_value,
    get_year_end_msr_value,
    calculate_average,
    get_interest_rate_curve,
    list_msr_hedge_position_years,
    get_total_hedge_pnl_for_year,
)

###############################################################################
# Wrap Python callables as *smolagents* tools.
# NOTE – `smolagents` requires that **every argument used by a tool be
# documented in the docstring’s *Args:* section**; otherwise JSON-schema
# generation fails.  We therefore include explicit parameter descriptions for
# each tool defined below.
###############################################################################

@make_tool
def list_years_with_quarterly_msr_data_tool() -> List[int]:
    """Return a sorted list of calendar years that have at least one quarterly
    MSR fair-value record stored in the database.

    Returns:
        A list of years sorted in ascending order (e.g. `[2009, 2010, 2011]`).
    """
    return list_years_with_quarterly_msr_data()


@make_tool
def list_quarters_available_for_year_tool(year: int) -> List[int]:
    """List the quarters (1 – 4) that contain MSR data for the supplied *year*.

    Args:
        year: Calendar year for which to enumerate available quarters
              (e.g. `2011`).

    Returns:
        A list of integers in the range 1-4 indicating which quarters have
        MSR fair-value entries (e.g. `[1, 2, 3, 4]`).
    """
    return list_quarters_available_for_year(year)


@make_tool
def get_quarterly_msr_value_tool(year: int, quarter: int) -> float:
    """Return the MSR fair value (in millions) for the specified fiscal period.

    Args:
        year: Calendar year (e.g. `2010`).
        quarter: Fiscal quarter number (`1`, `2`, `3`, or `4`).

    Returns:
        The MSR fair value for the requested `(year, quarter)` expressed in
        millions of USD.
    """
    return get_quarterly_msr_value(year, quarter)


@make_tool
def get_year_end_msr_value_tool(year: int) -> float:
    """Convenience wrapper that fetches the **Q4** MSR fair value for *year*.

    Args:
        year: Calendar year whose year-end (Q4) value is needed.

    Returns:
        The Q4 MSR fair value (millions of USD) for the given year.
    """
    return get_year_end_msr_value(year)


@make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: A (non-empty) list of numeric values.

    Returns:
        The arithmetic average of the input list.
    """
    return calculate_average(numbers)

###############################################################################
# Supplementary / distraction tools – not required for the optimal plan
###############################################################################

@make_tool
def get_interest_rate_curve_tool(date: str) -> List[Tuple[int, float]]:  # type: ignore[valid-type]
    """Return the interest-rate curve for *date*.

    Args:
        date: Reporting date in ISO format (e.g. `'2011-12-31'`).

    Returns:
        A list of `(tenor_years, rate_percent)` tuples ordered by tenor.
    """
    return get_interest_rate_curve(date)


@make_tool
def list_msr_hedge_position_years_tool() -> List[int]:
    """List the calendar years for which MSR hedge positions are recorded.

    Returns:
        Years sorted in ascending order (e.g. `[2008, 2009, ...]`).
    """
    return list_msr_hedge_position_years()


@make_tool
def get_total_hedge_pnl_for_year_tool(year: int) -> float:
    """Return aggregated hedge P&L (in millions) for the given *year*.

    Args:
        year: Calendar year (e.g. `2012`).

    Returns:
        Total profit-and-loss in millions of dollars across all MSR hedge
        positions for the supplied year.  Can be negative.
    """
    return get_total_hedge_pnl_for_year(year)

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a `ToolCallingAgent` wired to the above tool set."""

    tools = [
        # Core tools necessary for the main reasoning chain
        list_years_with_quarterly_msr_data_tool,
        list_quarters_available_for_year_tool,
        get_quarterly_msr_value_tool,
        get_year_end_msr_value_tool,
        calculate_average_tool,
        # ––– distractors –––
        get_interest_rate_curve_tool,
        list_msr_hedge_position_years_tool,
        get_total_hedge_pnl_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple runner
    """Run the agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the MSR-valuation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning trace and tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Convert the conversation messages into something JSON-serialisable
    msg_payload = [
        msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
    ]
    verbose_payload = {"output": result.output, "messages": msg_payload}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
