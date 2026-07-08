from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Acts as the *tool bridge* for `agent_runner.py`.
It exposes the exact same helpers that exist in `tools_augmented.py`,
wrapped with `@_make_tool` so that the *smolagents* framework can discover
and schema-inspect them.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_adjustment_categories,
    get_available_years_for_category,
    get_quarterly_adjustment,
    get_currency_rate,  # distraction – still exposed
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_adjustment_categories_tool() -> List[str]:
    """Return all tax-adjustment category names.

    Returns:
        List[str]: Alphabetically sorted list of category names that exist in
        the ledger (e.g. ``["international_operations", "nondeductible_expenses", …]``).
    """

    return list_adjustment_categories()


@_make_tool
def get_available_years_for_category_tool(category_name: str) -> List[int]:
    """Return fiscal years for which *category_name* contains data.

    Args:
        category_name (str): Exact category name as returned by
            ``list_adjustment_categories_tool``.

    Returns:
        List[int]: Sorted list of years, empty if category does not exist.
    """

    return get_available_years_for_category(category_name)


@_make_tool
def get_quarterly_adjustment_tool(
    year: int, category_name: str, quarter: int
) -> Optional[float]:
    """Return a single quarterly adjustment amount.

    Args:
        year (int): Fiscal year (e.g. ``2018``).
        category_name (str): Adjustment category name.
        quarter (int): Quarter number **1–4**.

    Returns:
        Optional[float]: Signed numeric value for the given key, or ``None`` if
        no record exists.
    """

    return get_quarterly_adjustment(year, category_name, quarter)


@_make_tool
def get_currency_rate_tool(day: str, currency: str) -> Optional[float]:
    """Fetch a (mostly irrelevant) FX rate.

    Args:
        day (str): Date in ISO format ``YYYY-MM-DD``.
        currency (str): ISO currency code, e.g. ``"USD"``.

    Returns:
        Optional[float]: Synthetic exchange-rate or ``None``.
    """

    return get_currency_rate(day, currency)


###############################################################################
# List consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_adjustment_categories_tool,
    get_available_years_for_category_tool,
    get_quarterly_adjustment_tool,
    get_currency_rate_tool,  # distraction but intentionally present
]
