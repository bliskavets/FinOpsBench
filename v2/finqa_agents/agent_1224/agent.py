import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    filter_companies_by_substring,
    get_quarterly_dividends,
    compute_annual_dividend,
    compute_percentage_increase,
    get_stock_price_on_date,
    get_average_close_price,
)

###############################################################################
# Helper – wrap each business function with smolagents @tool so the LLM can
# call it.  The wrapper docstring **MUST** list every argument so that
# smolagents can build the JSON schema without errors.
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return a list with the *exact* company names stored in the database.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """
    return list_companies()


@_make_tool
def filter_companies_by_substring_tool(substr: str) -> List[str]:
    """Find company names that contain a given substring.

    Args:
        substr (str): Case-insensitive substring to search for (e.g., "delphi").

    Returns:
        List[str]: Company names whose *lower-cased* form contains *substr*.
    """
    return filter_companies_by_substring(substr)


@_make_tool
def get_quarterly_dividends_tool(company_name: str, fiscal_year: int) -> List[float]:
    """Retrieve the four quarterly dividend amounts for a firm in a year.

    Args:
        company_name (str): Exact name of the company (must match DB entry).
        fiscal_year  (int): Fiscal year of interest (e.g., 2016).

    Returns:
        List[float]: A list of **four** floats corresponding to Q1–Q4 dividends
        expressed in USD per share.
    """
    return get_quarterly_dividends(company_name, fiscal_year)


@_make_tool
def compute_annual_dividend_tool(quarterly_amounts: List[float]) -> float:
    """Convert four quarterly dividends into a single annual number.

    Args:
        quarterly_amounts (List[float]): The four quarterly dividend values.

    Returns:
        float: Total dividend per share for the fiscal year (USD).
    """
    return compute_annual_dividend(quarterly_amounts)


@_make_tool
def compute_percentage_increase_tool(old_value: float, new_value: float) -> int:
    """Calculate the percentage increase from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline numeric value.
        new_value (float): New numeric value to compare against *old_value*.

    Returns:
        int: Percentage increase, rounded to the nearest integer.
    """
    return compute_percentage_increase(old_value, new_value)

###############################################################################
# Distraction / supplementary tools – not required for the optimal answer
###############################################################################

@_make_tool
def get_stock_price_on_date_tool(company_name: str, iso_date: str) -> float:
    """Return the closing share price for a company on a specific date.

    Args:
        company_name (str): Exact company name.
        iso_date (str): ISO-formatted calendar date (YYYY-MM-DD).

    Returns:
        float: Closing share price in USD.
    """
    return get_stock_price_on_date(company_name, iso_date)


@_make_tool
def get_average_close_price_tool(company_name: str, year: int) -> float:
    """Compute the average daily closing price for a company in a calendar year.

    Args:
        company_name (str): Exact company name.
        year (int): Calendar year (e.g., 2016).

    Returns:
        float: Average close price in USD, rounded to four decimals.
    """
    return get_average_close_price(company_name, year)

###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a smolagents ToolCallingAgent wired to the above tools.

    Args:
        model_name (str): LLM name/id to use via the OpenAI API or compatible
            endpoint.
        api_key (Optional[str]): API key for authentication.
        api_base (Optional[str]): Alternate API base URL (for Azure/OAI proxy).

    Returns:
        ToolCallingAgent: Configured agent ready to `run(prompt)`.
    """

    tool_objects = [
        list_companies_tool,
        filter_companies_by_substring_tool,
        get_quarterly_dividends_tool,
        compute_annual_dividend_tool,
        compute_percentage_increase_tool,
        # distraction tools
        get_stock_price_on_date_tool,
        get_average_close_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed trace output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name/id")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
