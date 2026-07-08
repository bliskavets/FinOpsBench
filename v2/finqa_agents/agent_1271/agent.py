import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific business logic (wrapped later as tools)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    list_years_for_instrument,
    get_gross_contractual_amount,
    compute_percentage_change,
    list_metrics,
    list_units,
    convert_unit,
    get_average_daily_balance,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every argument **must** be documented so that smolagents can
# auto-generate JSON schemas for function calling.
# ---------------------------------------------------------------------------

@make_tool
def search_instruments_tool(keyword: str) -> List[str]:
    """Search for financial instruments whose canonical name or synonym contains the keyword.

    Args:
        keyword: A case-insensitive substring to look for inside instrument names and synonyms.

    Returns:
        A list of canonical instrument names matching the search criterion. If no instrument
        matches, the list is empty.
    """
    return search_instruments(keyword)


@make_tool
def list_years_for_instrument_tool(instrument_name: str) -> List[int]:
    """List the fiscal years for which *gross contractual amount* data exists.

    Args:
        instrument_name: The canonical name of the financial instrument (case insensitive).

    Returns:
        A sorted list of years (e.g. ``[2008, 2009]``). Empty list if the instrument is unknown
        or the metric is not available for any year.
    """
    return list_years_for_instrument(instrument_name)


@make_tool
def get_gross_contractual_amount_tool(
    instrument_name: str,
    year: int,
    unit: str = "millions",
) -> Optional[float]:
    """Retrieve the *gross contractual amount* for a given instrument and year.

    Args:
        instrument_name: Canonical instrument name (case insensitive).
        year: Calendar year for which the amount is requested (e.g. ``2009``).
        unit: Desired unit of measure for the returned amount. Default is ``"millions"``.

    Returns:
        The amount expressed in the requested unit, or ``None`` if no data is available.
    """
    return get_gross_contractual_amount(instrument_name, year, unit)


@make_tool
def compute_percentage_change_tool(
    old_amount: float,
    new_amount: float,
    decimals: int = 1,
) -> str:
    """Compute the percentage change between two numeric values.

    Args:
        old_amount: Baseline amount (denominator in the percentage calculation).
        new_amount: Follow-up amount to compare against *old_amount*.
        decimals: Number of decimal places to round the result to; default ``1``.

    Returns:
        The percentage change formatted as a string with a trailing percent sign, e.g.
        ``"-21.1%"`` or ``"5.3%"``.
    """
    return compute_percentage_change(old_amount, new_amount, decimals)


@make_tool
def list_metrics_tool() -> List[str]:
    """Return all metric names recognised by the dataset.

    Returns:
        A list of metric names sorted alphabetically.
    """
    return list_metrics()


@make_tool
def list_units_tool() -> List[str]:
    """Enumerate measurement units registered in the system.

    Returns:
        A list of unit strings such as ``["plain", "thousands", "millions", "billions"]``.
    """
    return list_units()


@make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* between two recognised units.

    Args:
        amount: Numeric value to be converted.
        from_unit: Unit in which *amount* is currently expressed.
        to_unit: Target unit for conversion.

    Returns:
        The converted numeric value in *to_unit*.
    """
    return convert_unit(amount, from_unit, to_unit)


@make_tool
def get_average_daily_balance_tool(instrument_name: str, year: int) -> Optional[float]:
    """Decoy helper – fetch *average daily balance* for an instrument/year if stored.

    Args:
        instrument_name: Canonical instrument name.
        year: Fiscal year.

    Returns:
        The average daily balance as a float, or ``None`` if not available. This tool is not
        required to solve the current task but is provided for additional exploration.
    """
    return get_average_daily_balance(instrument_name, year)


# List of all tools exposed to the agent
TOOLS = [
    search_instruments_tool,
    list_years_for_instrument_tool,
    get_gross_contractual_amount_tool,
    compute_percentage_change_tool,
    list_metrics_tool,
    list_units_tool,
    convert_unit_tool,
    get_average_daily_balance_tool,
]

# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a smolagents *ToolCallingAgent* wired to this module's tools.

    Args:
        model_name: Name (model_id) of the chat model to use, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key:    API key for the model provider (OpenAI-compatible).
        api_base:   Optional alternative API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for execution.
    """
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=12,          # generous budget
        verbosity_level=0,     # keep stdout clean (full trace saved separately)
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning trace (tool calls, messages, etc.)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument(
        "--api_base",
        default=None,
        help="Optional custom API base URL compatible with OpenAI format",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "final_answer": final_answer.strip(),
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages]
        if hasattr(result, "messages")
        else str(result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
