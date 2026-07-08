"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin adapter that exposes the helpers defined in ``tools_augmented.py`` as
*smolagents*-compatible tools.  Each helper is wrapped with the
``@smolagents.tools.tool`` decorator so that the agent can discover argument
schemas automatically.

The list named ``TOOLS`` is what ``agent_runner.py`` imports.
"""
from __future__ import annotations

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain helpers (all read-only; no mutation)                     #
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_report_details_by_year,
    list_expense_category_names,
    get_category_id_by_name,
    get_line_item_amount,
    list_all_line_items_for_year,  #  decoy
    get_average_expense_for_category_across_years,  #  decoy
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return all fiscal years that have a financial report.

    Args:
        None
    Returns:
        List[int]: Sorted list of fiscal years present in the database.
    """

    return list_available_fiscal_years()


@_make_tool
def get_report_details_by_year_tool(year: int) -> Dict[str, str]:
    """Fetch metadata for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g. ``2009``).

    Returns:
        Dict[str, str]: Dictionary such as ``{"report_id": 3, "created_ts": "..."}``.
    """

    return get_report_details_by_year(year)


@_make_tool
def list_expense_category_names_tool() -> List[str]:
    """List every expense category available in the database.

    Args:
        None
    Returns:
        List[str]: Category names (e.g. ``["Pretax Pension Expense", ...]``).
    """

    return list_expense_category_names()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Translate a category name to its internal identifier.

    Args:
        category_name (str): Exact category name (case-sensitive).

    Returns:
        int: The corresponding ``category_id`` primary key.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_line_item_amount_tool(report_id: int, category_id: int) -> int:
    """Return the amount (in millions USD) for a (report, category) pair.

    Args:
        report_id (int): Internal identifier from ``financial_reports`` table.
        category_id (int): Internal identifier from ``expense_categories`` table.

    Returns:
        int: Amount stored for that line-item, expressed in *millions* of USD.
    """

    return get_line_item_amount(report_id, category_id)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def list_all_line_items_for_year_tool(year: int) -> List[Tuple[str, int]]:
    """Return every (category, amount) pair for the specified fiscal year.

    Args:
        year (int): Fiscal year whose line-items you wish to inspect.

    Returns:
        List[Tuple[str, int]]: Example – ``[("Marketing Expense", 75), ...]``.
    """

    return list_all_line_items_for_year(year)


@_make_tool
def get_average_expense_for_category_across_years_tool(category_name: str) -> float:
    """Compute the mean expense of a category across all fiscal years.

    Args:
        category_name (str): Category to evaluate (e.g. "Health Care Costs").

    Returns:
        float: Arithmetic average in millions USD.  Provided mainly as a decoy.
    """

    return get_average_expense_for_category_across_years(category_name)

###############################################################################
# Public registry                                                             #
###############################################################################

TOOLS = [
    list_available_fiscal_years_tool,
    get_report_details_by_year_tool,
    list_expense_category_names_tool,
    get_category_id_by_name_tool,
    get_line_item_amount_tool,
    list_all_line_items_for_year_tool,               # decoy
    get_average_expense_for_category_across_years_tool,  # decoy
]

__all__ = ["TOOLS"]