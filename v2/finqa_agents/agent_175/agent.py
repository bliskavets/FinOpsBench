import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_segment_id,
    get_revenue_for_segment_id,
    calculate_percentage,
    list_all_segment_codes,
    get_fx_rate,
    get_regional_revenue,
)

# ---------------------------------------------------------------------------
# Wrap every domain function with the @tool decorator so that smolagents can
# expose it to the LLM.  Each function needs a proper docstring because the
# library auto-generates JSON-schemas from it.
# ---------------------------------------------------------------------------


@_tool
def find_segment_id_tool(segment_code: str) -> int:  # noqa: D401
    """Return the numeric *segment id* for *segment_code*.

    Args:
        segment_code: Short identifier of the business segment (e.g. ``"gfs"``).

    Returns:
        Internal numeric id or **-1** if the segment does not exist.
    """

    return find_segment_id(segment_code)


@_tool
def get_revenue_for_segment_id_tool(segment_id: int, year: int) -> float:  # noqa: D401
    """Return the revenue (millions USD) for the given *segment_id* and *year*.

    Args:
        segment_id: Numeric id obtained via :pyfunc:`find_segment_id_tool`.
        year: Fiscal year (e.g. ``2016``).

    Returns:
        Revenue amount in millions.  ``0.0`` if not found.
    """

    return get_revenue_for_segment_id(segment_id, year)


@_tool
def calculate_percentage_tool(part: float, whole: float, rounding: int = 0) -> str:  # noqa: D401
    """Express *part* as a percentage of *whole* and format it.

    Args:
        part: Numerator value.
        whole: Denominator value.
        rounding: Decimal places to keep (default ``0``).

    Returns:
        Percentage string like ``"46%"``.
    """

    return calculate_percentage(part, whole, rounding)


# ------------------------------ Noise tools ---------------------------------


@_tool
def list_all_segment_codes_tool() -> List[str]:  # noqa: D401
    """Return every segment code in the database (mostly for exploration).

    Returns:
        Alphabetically-sorted list of segment codes.
    """

    return list_all_segment_codes()


@_tool
def get_fx_rate_tool(year: int, currency: str) -> float:  # noqa: D401
    """Return the FX rate for *currency* ➜ USD in *year* (irrelevant for task).

    Args:
        year: Calendar year.
        currency: ISO currency code (e.g. ``"EUR"``).

    Returns:
        Exchange rate or ``0.0`` if absent.
    """

    return get_fx_rate(year, currency)


@_tool
def get_regional_revenue_tool(segment_code: str, region: str, year: int) -> float:  # noqa: D401
    """Return regional revenue (decoy tool – not needed for the answer).

    Args:
        segment_code: Business segment code (e.g. ``"gfs"``).
        region: Region code such as ``"EMEA"``.
        year: Fiscal year.

    Returns:
        Revenue amount in millions or ``0.0`` if not found.
    """

    return get_regional_revenue(segment_code, region, year)


# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent wired with the tools defined above
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create the smolagents `ToolCallingAgent` instance."""

    tools = [
        find_segment_id_tool,
        get_revenue_for_segment_id_tool,
        calculate_percentage_tool,
        list_all_segment_codes_tool,
        get_fx_rate_tool,
        get_regional_revenue_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the agent on the provided system prompt and store the results."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt txt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="Provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent -----------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist the short answer --------------------------------------------
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose trace ------------------------------------------------
    # Convert each ChatMessage object into a plain string to guarantee JSON serialisation
    messages_serialisable = [str(m) for m in run_result.messages]

    verbose_payload = {
        "final_answer": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()