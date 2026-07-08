from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
Expose the domain-specific helper functions defined in *tools_augmented.py*
as JSON-schema aware tools for the *smolagents* framework.  The
`agent_runner.py` script imports the `TOOLS` list defined here and feeds it
into a `ToolCallingAgent` instance so that an end-user can compose their own
reasoning logic while still having programmatic access to the database.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# External dependencies – domain helpers + smolagents decorator
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id_by_name,
    list_plan_categories,
    list_available_years_for_plan,
    get_expense_for_plan_year,
    sum_expenses_for_plan_between_years,
    list_years_and_amounts_by_category,
    get_currency_for_plan,
)
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#                            Wrapped tool functions
# ---------------------------------------------------------------------------

@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return the names of every benefit plan stored in the database.

    Returns:
        A list of plan names sorted alphabetically.
    """
    return list_all_plan_names()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:  # noqa: D401
    """Translate a human-readable *plan_name* into its internal identifier.

    Args:
        plan_name: Exact plan name as returned by `list_all_plan_names_tool`.

    Returns:
        The integer primary-key `plan_id` for the specified plan.
    """
    return get_plan_id_by_name(plan_name)


@_make_tool
def list_plan_categories_tool() -> List[str]:
    """List the distinct *category* labels used to classify benefit plans.

    Returns:
        A list of category strings, e.g. `["supplemental", "legacy", ...]`.
    """
    return list_plan_categories()


@_make_tool
def list_available_years_for_plan_tool(plan_id: int) -> List[int]:
    """Return the calendar years for which expense data exists for a plan.

    Args:
        plan_id: Internal identifier obtained via `get_plan_id_by_name_tool`.

    Returns:
        A list of integer years in ascending order.
    """
    return list_available_years_for_plan(plan_id)


@_make_tool
def get_expense_for_plan_year_tool(plan_id: int, year: int) -> float:
    """Retrieve a plan's expense amount for a specific year.

    Args:
        plan_id: Numeric identifier of the plan.
        year:    Calendar year for which the expense is requested.

    Returns:
        Expense amount expressed in *millions* of USD.
    """
    return get_expense_for_plan_year(plan_id, year)


@_make_tool
def sum_expenses_for_plan_between_years_tool(plan_id: int, start_year: int, end_year: int) -> float:
    """Return the total expenses for a plan across an inclusive year range.

    Args:
        plan_id:    Internal identifier of the plan.
        start_year: First year of the range (inclusive).
        end_year:   Final year of the range (inclusive).

    Returns:
        Sum of expenses over the specified period (float, millions USD).
    """
    return sum_expenses_for_plan_between_years(plan_id, start_year, end_year)


@_make_tool
def list_years_and_amounts_by_category_tool(category: str) -> List[Tuple[int, float]]:
    """Return `(year, amount)` pairs for every plan within a given category.

    Args:
        category: Category label such as "supplemental" or "legacy".

    Returns:
        A list of `(year, amount_million)` tuples in ascending year order.
    """
    return list_years_and_amounts_by_category(category)


@_make_tool
def get_currency_for_plan_tool(plan_id: int) -> str:
    """Return the ISO currency code associated with a plan's reported figures.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Currency code string, e.g. "USD".
    """
    return get_currency_for_plan(plan_id)

# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_plan_names_tool,
    get_plan_id_by_name_tool,
    list_plan_categories_tool,
    list_available_years_for_plan_tool,
    get_expense_for_plan_year_tool,
    sum_expenses_for_plan_between_years_tool,
    list_years_and_amounts_by_category_tool,
    get_currency_for_plan_tool,
]
