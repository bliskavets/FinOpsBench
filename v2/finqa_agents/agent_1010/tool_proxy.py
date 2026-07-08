from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions implemented in ``tools_augmented``
as *smolagents*-compatible tools.  The global ``TOOLS`` list is imported by
``agent_runner.py`` and therefore must contain **callable** objects already
wrapped with ``@smolagents.tools.tool`` so that the agent can invoke them via
function-calling messages.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_expense_categories,
    get_category_id,
    list_available_years,
    get_yearly_expense,
    get_operating_lease_expense,
    calculate_percentage_change,
    get_random_expense,
    sum_expenses_for_year,
)

###############################################################################
# Primary tools – **required** to solve the target question                    #
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return the names of every expense category stored in the database.

    Returns:
        A list of expense-category names (e.g. ``["operating_lease_rental", ...]``).
    """

    return list_expense_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the numeric id that corresponds to ``category_name``.

    Args:
        category_name: Human-readable name of an expense category (case-insensitive),
            e.g. ``"operating_lease_rental"``.

    Returns:
        Integer ``category_id`` that uniquely identifies the category in the
        database schema.
    """

    return get_category_id(category_name)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of every fiscal year present in the dataset.

    Returns:
        A list of 4-digit integers representing years (e.g. ``[2000, 2001, ...]``).
    """

    return list_available_years()


@_make_tool
def get_yearly_expense_tool(year: int, category_id: int) -> float:  # noqa: D401
    """Return the expense amount (in millions USD) for *one* year & category.

    Args:
        year: Fiscal year for which the expense is requested (e.g. ``2008``).
        category_id: Numeric id of the expense category obtained via
            :pyfunc:`get_category_id_tool`.

    Returns:
        Expense amount expressed in **millions** of USD for the given pair.
    """

    return get_yearly_expense(year, category_id)


@_make_tool
def get_operating_lease_expense_tool(year: int) -> float:
    """Convenience wrapper that directly returns *operating-lease rental* expense.

    Args:
        year: Fiscal year for which to retrieve the operating-lease rental
            expense (e.g. ``2009``).

    Returns:
        Expense amount (millions USD) for operating-lease rentals in ``year``.
    """

    return get_operating_lease_expense(year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    The formula applied is ``((new_value − old_value) / old_value) * 100``.

    Args:
        old_value: Baseline value (denominator in the percentage-change formula).
        new_value: New value whose change relative to ``old_value`` is measured.

    Returns:
        The percentage change as a floating-point number (not rounded).
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – **not required** for optimal reasoning  #
###############################################################################


@_make_tool
def get_random_expense_tool(year: int) -> float:  # noqa: D401
    """Return a random expense amount (any category) for the given fiscal year.

    Args:
        year: Fiscal year from which a random expense amount is sampled.

    Returns:
        A randomly selected expense figure (millions USD).
    """

    return get_random_expense(year)


@_make_tool
def sum_expenses_for_year_tool(year: int) -> float:  # noqa: D401
    """Return the total of **all** expense categories for a fiscal year.

    Args:
        year: Fiscal year whose total expenses are required.

    Returns:
        Sum of all recorded expenses for ``year`` (millions USD).
    """

    return sum_expenses_for_year(year)

###############################################################################
# Public list consumed by ``agent_runner.py``                                 #
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    get_category_id_tool,
    list_available_years_tool,
    get_yearly_expense_tool,
    get_operating_lease_expense_tool,
    calculate_percentage_change_tool,
    # distraction tools
    get_random_expense_tool,
    sum_expenses_for_year_tool,
]
