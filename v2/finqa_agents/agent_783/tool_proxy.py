"""tool_proxy.py – bridges `tools_augmented.py` with the smolagents
`ToolCallingAgent` expected by *agent_runner.py*.

Each public helper in `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator so that the agent can discover and invoke
it through the JSON-function-calling interface.
"""

from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level implementations (business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investment_categories as _list_all_investment_categories,
    list_liquid_categories as _list_liquid_categories,
    list_non_liquid_categories as _list_non_liquid_categories,
    get_investment_amount as _get_investment_amount,
    get_tangible_book_value as _get_tangible_book_value,
    get_balance_sheet_item as _get_balance_sheet_item,
    sum_investment_categories as _sum_investment_categories,
    calculate_percentage as _calculate_percentage,
)

# ---------------------------------------------------------------------------
# Public tool wrappers (decorated so smolagents can create JSON schemas)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_investment_categories_tool() -> List[str]:
    """Return every distinct investment-holding *category* in the database.

    Returns:
        A list of category strings (e.g. ["cash_equivalents", "private_equity" …]).
    """

    return _list_all_investment_categories()


@_make_tool
def list_liquid_categories_tool() -> List[str]:
    """Return investment-holding categories flagged as *liquid* (`is_liquid = 1`).

    Returns:
        List of liquid category names.
    """

    return _list_liquid_categories()


@_make_tool
def list_non_liquid_categories_tool() -> List[str]:
    """Return categories *not* considered liquid (`is_liquid = 0`).

    Returns:
        List of non-liquid category names.
    """

    return _list_non_liquid_categories()


@_make_tool
def get_investment_amount_tool(period_date: str, category: str) -> float:
    """Return the amount (in **billions USD**) for one investment category.

    Args:
        period_date: Reporting date in ISO format `YYYY-MM-DD` (e.g. "2009-12-31").
        category: Investment holding category (e.g. "cash_equivalents").
    Returns:
        Numeric amount expressed in billions of USD.
    """

    return _get_investment_amount(period_date, category)


@_make_tool
def get_tangible_book_value_tool(period_date: str) -> float:
    """Return tangible book value (billions USD) for the supplied date.

    Args:
        period_date: Reporting date in ISO `YYYY-MM-DD` format.
    Returns:
        Tangible book value in billions USD.
    """

    return _get_tangible_book_value(period_date)


@_make_tool
def get_balance_sheet_item_tool(period_date: str, item: str) -> float:
    """Generic accessor for any balance-sheet item in the database.

    Args:
        period_date: Reporting date (ISO `YYYY-MM-DD`).
        item: Balance-sheet field name (e.g. "total_assets").
    Returns:
        Amount (billions USD) associated with the item/date.
    """

    return _get_balance_sheet_item(period_date, item)


@_make_tool
def sum_investment_categories_tool(period_date: str, categories: List[str]) -> float:
    """Return the combined amount for several investment categories.

    Args:
        period_date: Reporting date (`YYYY-MM-DD`).
        categories: List of category names to sum (e.g. ["cash_equivalents", "mutual_fund_investments"].)
    Returns:
        Total amount (billions USD) for the specified categories.
    """

    return _sum_investment_categories(period_date, categories)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> int:
    """Return the rounded integer percentage `round((part / whole) * 100)`.

    Args:
        part: Numerator.
        whole: Denominator.
    Returns:
        Percentage as an integer (e.g. 64 for 0.64).
    """

    return _calculate_percentage(part, whole)


# ---------------------------------------------------------------------------
# Export list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_investment_categories_tool,
    list_liquid_categories_tool,
    list_non_liquid_categories_tool,
    get_investment_amount_tool,
    get_tangible_book_value_tool,
    get_balance_sheet_item_tool,
    sum_investment_categories_tool,
    calculate_percentage_tool,
]
