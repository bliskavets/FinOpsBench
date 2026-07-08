import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_company_segments,
    get_segment_revenue,
    sum_company_revenue,
    calculate_percentage_change,
    format_percent_round,
    get_company_acquisition_history,  # distractor
    get_average_fx_rate,              # distractor
)

###############################################################################
# 1️⃣  Wrap *each* callable in a smolagents Tool
###############################################################################


@make_tool
def list_companies_tool() -> List[str]:
    """Return all company names contained in the database.

    Returns:
        List[str]: Sorted list with every company name.
    """
    return list_companies()


@make_tool
def list_company_segments_tool(company_name: str) -> List[str]:
    """List the business segments that belong to a company.

    Args:
        company_name (str): Exact company name (e.g., "Aon").

    Returns:
        List[str]: Segment names associated with the company.
    """
    return list_company_segments(company_name)


@make_tool
def get_segment_revenue_tool(company_name: str, segment_name: str, year: int) -> float:
    """Retrieve segment-level revenue.

    Args:
        company_name (str): Target company (e.g., "Aon").
        segment_name (str): Business segment name (e.g., "HR Solutions").
        year (int): Fiscal year (e.g., 2011).

    Returns:
        float: Revenue in *millions* of USD for that segment and year.
    """
    return get_segment_revenue(company_name, segment_name, year)


@make_tool
def sum_company_revenue_tool(company_name: str, year: int) -> float:
    """Aggregate revenue across all segments for a company in a year.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.

    Returns:
        float: Total consolidated revenue (millions USD).
    """
    return sum_company_revenue(company_name, year)


@make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The newer value.
        old_value (float): The baseline value.

    Returns:
        float: Percentage change (e.g., 113.4).
    """
    return calculate_percentage_change(new_value, old_value)


@make_tool
def format_percent_round_tool(value: float) -> str:
    """Round a numeric percentage to the nearest whole number and add "%".

    Args:
        value (float): Numeric percentage.

    Returns:
        str: Formatted percentage string, e.g. "113%".
    """
    return format_percent_round(value)


# ------------------------------ Distraction tools ---------------------------


@make_tool
def get_company_acquisition_history_tool(company_name: str) -> List[Dict[str, Any]]:
    """Return acquisition events for *company_name* (likely unnecessary).

    Args:
        company_name (str): Name of the company.

    Returns:
        List[Dict[str, Any]]: Acquisition event dictionaries.
    """
    return get_company_acquisition_history(company_name)


@make_tool
def get_average_fx_rate_tool(currency_code: str, start_date: str, end_date: str) -> float:
    """Return the average USD exchange rate for a currency in a date range.

    Args:
        currency_code (str): ISO currency code (e.g., "EUR").
        start_date (str): Start date ISO-formatted (YYYY-MM-DD).
        end_date (str): End date ISO-formatted (YYYY-MM-DD).

    Returns:
        float: Average FX rate in the period.
    """
    return get_average_fx_rate(currency_code, start_date, end_date)

###############################################################################
# 2️⃣  Factory that creates the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to each declared tool."""

    tools = [
        list_companies_tool,
        list_company_segments_tool,
        get_segment_revenue_tool,
        sum_company_revenue_tool,
        calculate_percentage_change_tool,
        format_percent_round_tool,
        get_company_acquisition_history_tool,
        get_average_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent on a system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & execute agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs (plain + verbose)
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
