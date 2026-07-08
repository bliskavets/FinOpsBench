"""tool_proxy.py
Expose the augmented finance-domain helper functions to *smolagents* by wrapping
each with the `@tool` decorator and collecting them into the public ``TOOLS``
list consumed by ``agent_runner.py``.
"""

from __future__ import annotations

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions (defined in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    get_company_id,
    list_all_line_item_codes,
    find_line_item_codes_by_keywords,
    get_financial_amount,
    calculate_percentage_change,
    format_as_whole_percent,
    get_total_assets,
    random_financial_trivia,
)

###############################################################################
# Wrapper functions – every tool has a *Google-style* docstring so that the
# smolagents JSON-schema generator can extract **all argument descriptions**.
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Return company names that contain the supplied keyword.

    Args:
        keyword: Case-insensitive substring to search for within company names.

    Returns:
        A (possibly empty) list of matching company names.
    """

    return search_companies(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a human-readable company name into its surrogate integer ID.

    Args:
        company_name: Exact company name as returned by ``search_companies_tool``.

    Returns:
        The internal company identifier, or ``None`` if *company_name* is not
        found in the database.
    """

    return get_company_id(company_name)


@_make_tool
def list_all_line_item_codes_tool() -> List[str]:
    """List every machine-readable line-item code present in the database.

    Returns:
        A list of snake_case strings such as ``total_trade_receivables_net``.
    """

    return list_all_line_item_codes()


@_make_tool
def find_line_item_codes_by_keywords_tool(keywords: List[str]) -> List[str]:
    """Find line-item codes whose code/description contains **all** keywords.

    Args:
        keywords: Case-insensitive keywords; underscores in codes are treated as
            spaces during the search.

    Returns:
        A (possibly empty) list of matching line-item codes.
    """

    return find_line_item_codes_by_keywords(keywords)


@_make_tool
def get_financial_amount_tool(company_id: int, line_item_code: str, year: int) -> Optional[float]:
    """Retrieve the amount (USD millions) for a given company / line-item / year.

    Args:
        company_id: Surrogate company identifier.
        line_item_code: Machine-readable line-item code, e.g. ``total_trade_receivables_net``.
        year: Fiscal year of interest (e.g., 2016).

    Returns:
        The amount expressed in millions of USD, or ``None`` if the record is
        missing.
    """

    return get_financial_amount(company_id, line_item_code, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The value for the later period.
        old_value: The value for the earlier period (must be non-zero).

    Returns:
        The signed percentage change – positive for an increase, negative for a
        decrease.  For example, ``-5.0`` represents a 5 % decline.
    """

    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_as_whole_percent_tool(value: float) -> str:
    """Format *value* as a whole-number percentage string.

    Args:
        value: A percentage expressed as a float (e.g., ``-5.3123``).

    Returns:
        The value rounded to the nearest whole percent followed by a ``%``
        sign, e.g. ``"-5%"``.
    """

    return format_as_whole_percent(value)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not strictly required to solve the task)
# ---------------------------------------------------------------------------


@_make_tool
def get_total_assets_tool(company_name: str, year: int) -> Optional[float]:
    """Fetch *Total Assets* for the specified company and year (USD millions).

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        Total assets in millions of USD, or ``None`` if unavailable.
    """

    return get_total_assets(company_name, year)


@_make_tool
def random_financial_trivia_tool() -> str:
    """Return a random, utterly useless piece of financial trivia.

    Returns:
        A whimsical string with no relevance to the benchmark task.
    """

    return random_financial_trivia()


# ---------------------------------------------------------------------------
# Public collection imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    search_companies_tool,
    get_company_id_tool,
    list_all_line_item_codes_tool,
    find_line_item_codes_by_keywords_tool,
    get_financial_amount_tool,
    calculate_percentage_change_tool,
    format_as_whole_percent_tool,
    get_total_assets_tool,
    random_financial_trivia_tool,
]
