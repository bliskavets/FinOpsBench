from __future__ import annotations

"""tool_proxy.py – exposes the domain-specific helpers from tools_augmented.py
as *smolagents*-compatible Tool objects so that agent_runner.py can simply
import the ``TOOLS`` list and build a ToolCallingAgent.

IMPORTANT:  *smolagents* automatically turns annotated Python functions into
JSON-schema based "tool" objects by inspecting their signatures **and** their
Google-style docstrings.  Therefore **every** parameter appearing in a
function signature *must* be documented under an ``Args:`` section (same for
``Returns:``).  Omitting a parameter description leads to a
``DocstringParsingException``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_all_earnings_categories,
    get_category_id,
    get_earnings_amount,
    get_total_stock_comp,
    compare_amounts_is_first_greater,
    get_raw_stock_comp_records,
)

###############################################################################
# Each helper is wrapped with @_make_tool so that *smolagents* can generate the
# requisite JSON schema automatically.  Keep doc-strings explicit: provide a
# short description followed by *Args:* / *Returns:* sections that cover every
# item appearing in the signature.
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of all companies present in the synthetic dataset.

    Args:
    Returns:
        List[str]: Alphabetically-sorted list of company names.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Full company name (case-insensitive).
    Returns:
        int: The corresponding ``company_id``.
    """

    return get_company_id(company_name)


@_make_tool
def list_all_earnings_categories_tool() -> List[str]:
    """List every earnings-category available in the dataset.

    Args:
    Returns:
        List[str]: Category names sorted alphabetically.
    """

    return list_all_earnings_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate an earnings-category name into its numeric identifier.

    Args:
        category_name (str): Category name (case-insensitive).
    Returns:
        int: The corresponding ``category_id``.
    """

    return get_category_id(category_name)


@_make_tool
def get_earnings_amount_tool(company_name: str, year: int, category_name: str) -> float:
    """Return the amount (in millions USD) that a company recognised in a
    given category for a specific fiscal year.

    Args:
        company_name (str): e.g. "PPG Industries".
        year (int): Four-digit fiscal year (e.g. 2010).
        category_name (str): Earnings-category, e.g. "interest income".
    Returns:
        float: The numeric amount (positive for income, negative for loss).
    """

    return get_earnings_amount(company_name, year, category_name)


@_make_tool
def get_total_stock_comp_tool(company_name: str, year: int) -> float:
    """Return the total stock-based compensation cost for the company/year.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.
    Returns:
        float: Stock-based compensation cost (millions USD).
    """

    return get_total_stock_comp(company_name, year)


@_make_tool
def compare_amounts_is_first_greater_tool(first_amount: float, second_amount: float) -> bool:
    """Utility function that checks whether ``first_amount`` is strictly
    greater than ``second_amount``.

    Args:
        first_amount (float): First numeric value.
        second_amount (float): Second numeric value.
    Returns:
        bool: ``True`` if *first_amount* > *second_amount*.
    """

    return compare_amounts_is_first_greater(first_amount, second_amount)


@_make_tool
def get_raw_stock_comp_records_tool(company_name: str, year: int) -> List[Tuple[str, float]]:
    """Return the raw per-cost-centre breakdown of stock-based compensation
    costs for a company in a given year.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.
    Returns:
        List[Tuple[str, float]]: Tuples of ``(cost_center_name, cost)``.
    """

    return get_raw_stock_comp_records(company_name, year)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    list_all_earnings_categories_tool,
    get_category_id_tool,
    get_earnings_amount_tool,
    get_total_stock_comp_tool,
    compare_amounts_is_first_greater_tool,
    get_raw_stock_comp_records_tool,
]
