from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the exact same toolbox as defined in *tools_augmented.py*
so that it can be consumed by **smolagents**.  Each wrapper is decorated with
`@_make_tool`, which turns the plain Python function into a *smolagents* tool
object (i.e. it gains a JSON-schema signature and a `.run()` method).

Only the thin wrappers live here – the heavy lifting is still delegated to the
original implementations in *tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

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

###############################################################################
# Core wrappers
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names contained in the synthetic finance database.

    Returns:
        A list with company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def list_report_dates_tool(company_name: str) -> List[str]:
    """Return all report dates available for *company_name*.

    Args:
        company_name: Exact name of the company (e.g., "3M").

    Returns:
        A list of ISO-formatted dates (YYYY-MM-DD) sorted chronologically.
    """

    return list_report_dates(company_name)


@_make_tool
def list_maturity_buckets_tool() -> List[str]:
    """Return every maturity-bucket label recognised in the data model.

    Returns:
        A list of strings like "due in one year or less".
    """

    return list_maturity_buckets()


@_make_tool
def get_amount_tool(company_name: str, report_date: str, bucket_name: str) -> float:
    """Fetch the dollar *amount* (in millions) for one bucket of one report.

    Args:
        company_name: Company to query (case-sensitive, e.g., "3M").
        report_date:  Filing date in ISO format (YYYY-MM-DD).
        bucket_name:  Maturity-bucket label.

    Returns:
        The numeric balance in millions of USD.
    """

    return get_amount(company_name, report_date, bucket_name)


@_make_tool
def get_total_marketable_securities_tool(company_name: str, report_date: str) -> float:
    """Return the *total marketable securities* balance for a report.

    Args:
        company_name: Company identifier.
        report_date:  ISO date string (YYYY-MM-DD).

    Returns:
        Total marketable securities in millions USD.
    """

    return get_total_marketable_securities(company_name, report_date)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute `part / whole` and format it as a percentage string.

    Args:
        part:     Numerator.
        whole:    Denominator (must be non-zero).
        decimals: Number of digits to keep after the decimal point.

    Returns:
        Percentage string such as "21.8%".
    """

    return calculate_percentage(part, whole, decimals)


@_make_tool
def get_percentage_of_bucket_tool(
    company_name: str,
    report_date: str,
    bucket_name: str,
    decimals: int = 1,
) -> str:
    """Shortcut – directly returns the bucket as % of total securities.

    Args:
        company_name: Company name.
        report_date:  YYYY-MM-DD date.
        bucket_name:  Bucket whose proportion is required.
        decimals:     Digits after the decimal point.

    Returns:
        Percentage string (e.g., "21.8%").
    """

    return get_percentage_of_bucket(company_name, report_date, bucket_name, decimals)

###############################################################################
# Supplementary / distractor wrappers – not needed for the optimal path
###############################################################################


@_make_tool
def get_average_balance_for_bucket_tool(bucket_name: str) -> float:
    """Return the *average* balance for *bucket_name* across all companies.

    Args:
        bucket_name: Maturity-bucket label.

    Returns:
        Average amount in millions USD.
    """

    return get_average_balance_for_bucket(bucket_name)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random, inspirational finance quote (pure distraction)."""

    return get_random_financial_quote()


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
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
