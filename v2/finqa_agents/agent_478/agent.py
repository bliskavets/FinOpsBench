import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions that actually query the augmented database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_report_dates,
    list_maturity_buckets,
    get_amount,
    get_total_marketable_securities,
    calculate_percentage,
    get_percentage_of_bucket,
    get_average_balance_for_bucket,
    get_random_financial_quote,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every function below **must** have a Google-style docstring
# that documents *all* parameters so that `smolagents` can derive the JSON
# schema without raising `DocstringParsingException`.
# ---------------------------------------------------------------------------


@_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the synthetic finance database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_tool
def list_report_dates_tool(company_name: str) -> List[str]:
    """Return every report date available for *company_name*.

    Args:
        company_name: Exact name of the company whose filing dates you want
            to inspect (e.g., "3M").

    Returns:
        A list of ISO-formatted dates (YYYY-MM-DD) sorted chronologically.
    """

    return list_report_dates(company_name)


@_tool
def list_maturity_buckets_tool() -> List[str]:
    """Return all maturity-bucket labels recognised in the data model.

    Returns:
        A list of bucket names such as "due in one year or less".
    """

    return list_maturity_buckets()


@_tool
def get_amount_tool(company_name: str, report_date: str, bucket_name: str) -> float:
    """Fetch the dollar *amount* (in millions) for one company/date/bucket.

    Args:
        company_name: Company to look up (e.g., "3M").
        report_date:  Reporting date in ISO format (YYYY-MM-DD).
        bucket_name:  Maturity bucket label (case-insensitive match).

    Returns:
        The numeric balance in millions of USD.
    """

    return get_amount(company_name, report_date, bucket_name)


@_tool
def get_total_marketable_securities_tool(company_name: str, report_date: str) -> float:
    """Return the *total marketable securities* figure for a filing.

    Args:
        company_name: Company whose report you are querying.
        report_date:  ISO date string representing the report (YYYY-MM-DD).

    Returns:
        The total marketable securities balance (millions USD).
    """

    return get_total_marketable_securities(company_name, report_date)


@_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute `part / whole` and format it as a percentage string.

    Args:
        part:     Numerator value.
        whole:    Denominator value (must be non-zero).
        decimals: Number of digits to keep after the decimal point.

    Returns:
        Percentage string such as "21.8%".
    """

    return calculate_percentage(part, whole, decimals)


@_tool
def get_percentage_of_bucket_tool(
    company_name: str,
    report_date: str,
    bucket_name: str,
    decimals: int = 1,
) -> str:
    """One-shot helper that returns the bucket as % of total securities.

    Args:
        company_name: Company identifier.
        report_date:  Filing date (YYYY-MM-DD).
        bucket_name:  Bucket whose proportion you need.
        decimals:     Digits after the decimal point in the output.

    Returns:
        Percentage string (e.g., "21.8%").
    """

    return get_percentage_of_bucket(company_name, report_date, bucket_name, decimals)


# ---------------------------------------------------------------------------
# Distractor / non-essential tools – kept to mirror the system prompt list
# ---------------------------------------------------------------------------


@_tool
def get_average_balance_for_bucket_tool(bucket_name: str) -> float:
    """Return the *average* balance for *bucket_name* across all companies.

    Args:
        bucket_name: Maturity-bucket label.

    Returns:
        Average amount (millions USD) across the entire dataset.
    """

    return get_average_balance_for_bucket(bucket_name)


@_tool
def get_random_financial_quote_tool() -> str:
    """Return a random, inspirational finance quote (pure distraction).

    Returns:
        A short quotation string.
    """

    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the toolbox defined above.

    Args:
        model_name: Name/ID of the chat model to use (e.g., gpt-3.5-turbo-0613).
        api_key:    API key for the backend model provider.
        api_base:   Optional overriding base URL for self-hosted endpoints.

    Returns:
        An instance of ToolCallingAgent ready for inference.
    """

    tool_objects = [
        list_companies_tool,
        list_report_dates_tool,
        list_maturity_buckets_tool,
        get_amount_tool,
        get_total_marketable_securities_tool,
        calculate_percentage_tool,
        get_percentage_of_bucket_tool,
        get_average_balance_for_bucket_tool,
        get_random_financial_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the finance QA agent with external tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the reasoning trace & tool invocations",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()