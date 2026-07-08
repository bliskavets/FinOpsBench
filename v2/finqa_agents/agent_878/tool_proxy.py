from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions found in ``tools_augmented.py`` to *smolagents*
by decorating them with ``@tool``.

The *smolagents* JSON-schema generator is rather strict – every parameter
listed in the function signature MUST be documented under an ``Args:``
section of the docstring (Google-style) and the return value must appear
under ``Returns:``.  Omitting any of these pieces results in a
``DocstringParsingException`` at import time.  The wrappers below therefore
follow the required convention exactly.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions (already implemented)                         |
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    get_recent_years_for_category,
    get_yearly_expense,
    get_quarterly_expense,  # <- deliberate decoy, still exposed
    calculate_average,
    round_to_nearest_25,
)

###############################################################################
#                                 Wrappers                                   #
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return every distinct expense-category name stored in the database.

    Returns:
        List[str]:
            A list of category names, e.g. ``["Advertising Costs", "Legal", ...]``.
    """

    return list_expense_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable expense category into its numeric ID.

    Args:
        category_name: Exact name of the category as stored in the DB
            (for example ``"Advertising Costs"``).

    Returns:
        int: The primary-key identifier of the category inside the database.
    """

    return get_category_id(category_name)


@_make_tool
def get_recent_years_for_category_tool(category_name: str, limit: int = 3) -> List[int]:
    """Return the latest fiscal years in which data exist for *category_name*.

    Args:
        category_name: Human-readable expense category (e.g. ``"Advertising Costs"``).
        limit: Maximum number of years to return.  Defaults to **3**.

    Returns:
        List[int]: Years sorted newest → oldest, e.g. ``[2015, 2014, 2013]``.
    """

    return get_recent_years_for_category(category_name, limit)


@_make_tool
def get_yearly_expense_tool(category_name: str, year: int) -> int:
    """Fetch the annual spend (in millions USD) for a given category & year.

    Args:
        category_name: Expense category to query.
        year: Fiscal year to look up (for instance **2015**).

    Returns:
        int: Total amount, in millions of dollars, recorded for that category.
    """

    return get_yearly_expense(category_name, year)


@_make_tool
def get_quarterly_expense_tool(year: int, quarter: int, category_name: str) -> int:
    """Retrieve the spend recorded for *one* quarter of a specific category.

    Note:
        This is a **decoy** tool – it is *not* required for solving the task
        but is exposed to keep parity with the full helper toolkit.

    Args:
        year: Fiscal year (e.g. **2014**).
        quarter: Quarter number (**1**–**4**).
        category_name: Expense category to query.

    Returns:
        int: Spend in millions of USD for that quarter/category.
    """

    return get_quarterly_expense(year, quarter, category_name)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: A list of numeric values.

    Returns:
        float: The average of the supplied numbers.
    """

    return calculate_average(values)


@_make_tool
def round_to_nearest_25_tool(value: float) -> int:
    """Round *value* to the nearest multiple of 25 (millions).

    Args:
        value: Numeric input to round.

    Returns:
        int: ``value`` rounded to the nearest 25 (e.g. **271 → 275**).
    """

    return round_to_nearest_25(value)


###############################################################################
# Public registry consumed by ``agent_runner.py``                            #
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    get_category_id_tool,
    get_recent_years_for_category_tool,
    get_yearly_expense_tool,
    get_quarterly_expense_tool,  # decoy – still exposed
    calculate_average_tool,
    round_to_nearest_25_tool,
]
