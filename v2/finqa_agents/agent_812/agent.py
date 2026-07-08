import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*                 
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fund_names_by_type,
    get_fund_annual_redemption_years,
    get_fund_redemption_amount_billion,
    get_fund_latest_redemption,
    get_fund_report_dates,
    get_fund_fair_value_million,
    convert_billion_to_million,
    convert_million_to_billion,
    total_fair_value_by_type,
    average_redemption_amount_billion_by_type,
)

################################################################################
# Tool wrappers with **fully-specified docstrings** so SmolAgents can build   #
# JSON schemas without errors.                                                #
################################################################################

@_make_tool
def list_fund_names_by_type_tool(fund_type: str) -> List[str]:
    """Return the names of every fund that matches *fund_type*.

    Args:
        fund_type: Text label of the fund’s category (e.g. "hedge", "credit").

    Returns:
        A list of fund names (strings) whose *fund_type* equals the argument.
    """
    return list_fund_names_by_type(fund_type)


@_make_tool
def get_fund_annual_redemption_years_tool(fund_name: str) -> List[int]:
    """List all fiscal years in which *fund_name* had a redemption event.

    Args:
        fund_name: Exact name of the fund (case-sensitive).

    Returns:
        Sorted list of 4-digit fiscal-year integers for which redemption data
        exist.  Empty list if none exist.
    """
    return get_fund_annual_redemption_years(fund_name)


@_make_tool
def get_fund_redemption_amount_billion_tool(fund_name: str, year_end: int) -> Optional[float]:
    """Redemption amount (in **billions** USD) for *fund_name* in *year_end*.

    Args:
        fund_name: Exact name of the fund.
        year_end:  Four-digit fiscal year (e.g., 2012).

    Returns:
        Redemption amount in billions of USD, or *None* if no record exists.
    """
    return get_fund_redemption_amount_billion(fund_name, year_end)


@_make_tool
def get_fund_latest_redemption_tool(fund_name: str) -> Optional[Dict[str, Any]]:
    """Most-recent redemption record for *fund_name*.

    Args:
        fund_name: Exact name of the fund.

    Returns:
        Dict with keys {"year_end": int, "amount_billion": float} for the most
        recent redemption, or *None* if the fund has no redemptions.
    """
    return get_fund_latest_redemption(fund_name)


@_make_tool
def get_fund_report_dates_tool(fund_name: str) -> List[str]:
    """All report-date strings for which holdings exist for *fund_name*.

    Args:
        fund_name: Exact name of the fund.

    Returns:
        List of ISO-formatted date strings (YYYY-MM-DD).
    """
    return get_fund_report_dates(fund_name)


@_make_tool
def get_fund_fair_value_million_tool(fund_name: str, report_date: str) -> Optional[float]:
    """Fair-value of *fund_name* on *report_date* (in **millions** USD).

    Args:
        fund_name: Exact name of the fund.
        report_date: Date string in ISO format (YYYY-MM-DD).

    Returns:
        Fair-value in millions USD or *None* if no record found.
    """
    return get_fund_fair_value_million(fund_name, report_date)


@_make_tool
def convert_billion_to_million_tool(amount_billion: float) -> float:
    """Convert *amount_billion* to millions (1 B = 1,000 M).

    Args:
        amount_billion: Monetary value expressed in billions of USD.

    Returns:
        Equivalent amount expressed in millions of USD.
    """
    return convert_billion_to_million(amount_billion)


@_make_tool
def convert_million_to_billion_tool(amount_million: float) -> float:
    """Convert *amount_million* to billions (1,000 M = 1 B).

    Args:
        amount_million: Monetary value expressed in millions of USD.

    Returns:
        Equivalent amount expressed in billions of USD.
    """
    return convert_million_to_billion(amount_million)


@_make_tool
def total_fair_value_by_type_tool(fund_type: str, report_date: str) -> float:
    """Aggregate fair-value (millions USD) across ALL funds of *fund_type*.

    Args:
        fund_type: Category label (e.g., "hedge").
        report_date: ISO date string, e.g., "2012-12-31".

    Returns:
        Sum of *fair_value_million* across every fund of that type on the
        specified report date.  Returns 0.0 if no data are available.
    """
    return total_fair_value_by_type(fund_type, report_date)


@_make_tool
def average_redemption_amount_billion_by_type_tool(fund_type: str) -> Optional[float]:
    """Average annual redemption amount for the given *fund_type*.

    Args:
        fund_type: Category label (e.g., "credit").

    Returns:
        Average redemption amount in billions USD, or *None* if no redemptions
        exist for that fund type.
    """
    return average_redemption_amount_billion_by_type(fund_type)


###############################################################################
# Helper to build the agent                                                   #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ToolCallingAgent pre-loaded with finance tools."""

    tool_objects = [
        list_fund_names_by_type_tool,
        get_fund_annual_redemption_years_tool,
        get_fund_redemption_amount_billion_tool,
        get_fund_latest_redemption_tool,
        get_fund_report_dates_tool,
        get_fund_fair_value_million_tool,
        convert_billion_to_million_tool,
        convert_million_to_billion_tool,
        total_fair_value_by_type_tool,
        average_redemption_amount_billion_by_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning traces in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
