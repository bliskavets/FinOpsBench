from __future__ import annotations

"""tool_proxy.py – Adapter exposing the augmented finance helpers as
*smolagents*-compatible tools.

Every function is wrapped with the `@_make_tool` decorator **and** has a
Google-style docstring that explicitly documents **all** parameters.  This is
necessary because *smolagents* parses the docstrings to build the JSON schema
that is sent to the LLM at run-time.  Omitting a parameter description would
raise a `DocstringParsingException`, therefore each argument is now fully
specified.

The list `TOOLS` collected at the end is what `agent_runner.py` imports.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_available_data,
    get_all_expense_categories,
    get_expense_amount_by_category,
    get_total_operating_expense_summary,
    get_expense_ratio_to_total,
    get_fuel_statistics,
)

# ---------------------------------------------------------------------------
# Wrapped helpers – all docstrings follow Google-style formatting so that
# *smolagents* can auto-derive the JSON schema without errors.
# ---------------------------------------------------------------------------


@_make_tool
def list_years_with_available_data_tool() -> List[int]:
    """Return every fiscal year for which **any** data exists.

    Returns:
        List[int]: Sorted list of fiscal years present in the synthetic
        database.
    """

    return list_years_with_available_data()


@_make_tool
def get_all_expense_categories_tool() -> List[str]:
    """Return the names of all tracked operating-expense categories.

    Returns:
        List[str]: Category names such as ``"Fuel"``, ``"Labour"`` …
    """

    return get_all_expense_categories()


@_make_tool
def get_expense_amount_by_category_tool(year: int, category_name: str) -> Optional[float]:
    """Return how much (in millions USD) was spent on *category* in *year*.

    Args:
        year (int): Fiscal year, e.g. ``2018``.
        category_name (str): Expense category, e.g. ``"Fuel"``.

    Returns:
        Optional[float]: Amount in millions of USD, or ``None`` if the
        specified combination is unavailable in the database.
    """

    return get_expense_amount_by_category(year, category_name)


@_make_tool
def get_total_operating_expense_summary_tool(year: int) -> Optional[float]:
    """Return the pre-computed **total** operating expenses for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2018``.

    Returns:
        Optional[float]: Total operating expenses in millions USD, or
        ``None`` if the year is not present in the summary table.
    """

    return get_total_operating_expense_summary(year)


@_make_tool
def get_expense_ratio_to_total_tool(year: int, category_name: str) -> Optional[float]:
    """Return what percentage of total expenses *category* represents.

    Args:
        year (int): Fiscal year, e.g. ``2018``.
        category_name (str): Expense category, e.g. ``"Fuel"``.

    Returns:
        Optional[float]: Percentage value (for example ``23.6``) or ``None``
        if required data is missing.
    """

    return get_expense_ratio_to_total(year, category_name)


@_make_tool
def get_fuel_statistics_tool(year: int) -> Optional[Tuple[int, float]]:
    """Return fuel statistics for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2018``.

    Returns:
        Optional[Tuple[int, float]]: ``(gallons_burned, avg_price_per_gallon)``
        or ``None`` if the year is not found in the `fuel_stats` table.
    """

    return get_fuel_statistics(year)


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_years_with_available_data_tool,
    get_all_expense_categories_tool,
    get_expense_amount_by_category_tool,
    get_total_operating_expense_summary_tool,
    get_expense_ratio_to_total_tool,
    get_fuel_statistics_tool,
]
