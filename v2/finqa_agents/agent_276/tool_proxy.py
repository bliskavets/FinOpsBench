from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin "adapter" layer that turns the low-level helper functions defined in
`tools_augmented.py` into *smolagents* compatible **Tool** objects.  The heavy
logic lives in `tools_augmented.py`; here we only:

1. Import the raw helper functions.
2. Wrap each of them with the `@_make_tool` decorator from *smolagents*.
3. Collect the decorated callables in the `TOOLS` list so that
   `agent_runner.py` can simply do `from tool_proxy import TOOLS`.

Every docstring follows the *Google* style required by *smolagents* –
all parameters are documented under an ``Args`` block and the return value
under a ``Returns`` block.  Without those sections the JSON-schema generation
inside *smolagents* will fail.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool  # noqa: N812  (keep original name)

# ---------------------------------------------------------------------------
# Import underlying helpers
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip
    list_available_years,
    list_expense_categories_for_year,
    get_category_amount,
    get_category_percent_of_total,
    compute_total_from_amount_and_percent,
    get_fuel_consumption_stats,
    list_top_expense_categories_by_amount,
    get_total_expenses_via_sum,
)

###############################################################################
#                               Core wrappers                                #
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year present in the database.

    Args:
    Returns:
        A list of fiscal years in ascending order, e.g. ``[2014, 2015, ...]``.
    """

    return list_available_years()


@_make_tool
def list_expense_categories_for_year_tool(year: int) -> List[str]:
    """Get all operating-expense categories recorded for *year*.

    Args:
        year: Fiscal year whose categories should be returned (e.g. ``2018``).

    Returns:
        A list such as ``["Fuel", "Labor", "Maintenance", ...]``.
    """

    return list_expense_categories_for_year(year)


@_make_tool
def get_category_amount_tool(year: int, category: str) -> float:
    """Dollar amount (in millions) spent on *category* during *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2018``).
        category: Expense category name (case-insensitive).

    Returns:
        Amount expressed in **millions** of USD.
    """

    return float(get_category_amount(year, category))


@_make_tool
def get_category_percent_of_total_tool(year: int, category: str) -> float:
    """Percentage share of *category* in total operating expenses.

    Args:
        year: Fiscal year (e.g. ``2018``).
        category: Expense category (e.g. ``"Fuel"``).

    Returns:
        The category's percentage of total OPEX, e.g. ``23.6`` for 23.6 %.
    """

    return float(get_category_percent_of_total(year, category))


@_make_tool
def compute_total_from_amount_and_percent_tool(amount_millions: float, percent_of_total: float) -> float:
    """Compute total operating expenses given an amount & its percent share.

    Args:
        amount_millions: Dollar amount (in millions) of the category.
        percent_of_total: Percentage that the category represents of total OPEX.

    Returns:
        Implied total operating expenses in millions of USD.
    """

    return compute_total_from_amount_and_percent(amount_millions, percent_of_total)

###############################################################################
#                         Supplementary / distraction tools                  #
###############################################################################

@_make_tool
def get_fuel_consumption_stats_tool(year: int) -> Dict[str, float]:
    """Return physical fuel-consumption statistics for *year*.

    Args:
        year: Fiscal year (e.g. ``2018``).

    Returns:
        A dict with keys ``gallons`` (int) and ``avg_price_per_gallon`` (float).
    """

    gallons, price = get_fuel_consumption_stats(year)
    return {"gallons": gallons, "avg_price_per_gallon": price}


@_make_tool
def list_top_expense_categories_by_amount_tool(year: int, top_n: int = 3) -> List[Dict[str, float]]:
    """Return the *top_n* expense categories by absolute amount.

    Args:
        year: Fiscal year (e.g. ``2018``).
        top_n: Number of categories to list.  Defaults to 3.

    Returns:
        A list of dicts with keys ``category`` and ``amount_millions``.
    """

    rows = list_top_expense_categories_by_amount(year, top_n)
    return [{"category": cat, "amount_millions": amt} for cat, amt in rows]


@_make_tool
def get_total_expenses_via_sum_tool(year: int) -> float:
    """Return the sum of *all* category amounts for *year*.

    Args:
        year: Fiscal year (e.g. ``2018``).

    Returns:
        Total operating expenses in millions of USD.
    """

    return get_total_expenses_via_sum(year)

###############################################################################
#                             Public registry                                #
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_expense_categories_for_year_tool,
    get_category_amount_tool,
    get_category_percent_of_total_tool,
    compute_total_from_amount_and_percent_tool,
    get_fuel_consumption_stats_tool,
    list_top_expense_categories_by_amount_tool,
    get_total_expenses_via_sum_tool,
]
