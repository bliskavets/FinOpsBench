from __future__ import annotations

"""tool_proxy.py – makes the domain functions usable by *smolagents*.

The `agent_runner.py` script expects a module-level list named ``TOOLS`` that
contains fully-wrapped *smolagents* Tool objects.  Each wrapper below merely
forwards the call to the underlying business-logic function located in
``tools_augmented.py`` but provides a complete, Google-style docstring so that
`smolagents` can auto-generate a JSON schema for the tool signature.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions (database queries & helpers)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_expense_category_id,
    list_years_with_expense,
    get_expense_amount,
    get_expenses_for_year,
    calculate_percent_increase,
    # Distractors – included for completeness --------------------------------
    get_total_lease_commitment,
    get_performance_share_fair_value,
)

###############################################################################
# Properly documented tool wrappers – required by smolagents for schema build
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return a list of every expense category in the dataset.

    Returns:
        A list of category names sorted alphabetically (e.g.,
        ``["Advertising Expense", "Rent Expense", ...]``).
    """

    return list_expense_categories()


@_make_tool
def get_expense_category_id_tool(category_name: str) -> int:
    """Convert a human-readable category name to its internal identifier.

    Args:
        category_name: Exact name of the expense category (for example,
            "Rent Expense").  The name is case-sensitive and must match the
            string returned by :pyfunc:`list_expense_categories_tool`.

    Returns:
        The integer primary-key value that uniquely identifies the supplied
        category in the database.
    """

    return get_expense_category_id(category_name)


@_make_tool
def list_years_with_expense_tool(category_id: int) -> List[int]:
    """List the fiscal years for which a category has recorded expenses.

    Args:
        category_id: Numeric identifier obtained via
            :pyfunc:`get_expense_category_id_tool`.

    Returns:
        A sorted list of fiscal years (e.g., ``[2011, 2012, 2013]``).
    """

    return list_years_with_expense(category_id)


@_make_tool
def get_expense_amount_tool(category_id: int, year: int) -> float:
    """Fetch the dollar amount for one category in one year.

    Args:
        category_id: Numeric identifier of the expense category.
        year: Fiscal year whose expense amount is requested.

    Returns:
        The expense amount expressed in *millions* of U.S. dollars.
    """

    return get_expense_amount(category_id, year)


@_make_tool
def get_expenses_for_year_tool(year: int) -> Dict[str, float]:
    """Return *all* expense categories and amounts for a given year.

    Args:
        year: Fiscal year of interest (e.g., ``2013``).

    Returns:
        A mapping of ``{category_name: amount_in_millions}`` for every expense
        category recorded in the supplied year.
    """

    return get_expenses_for_year(year)


@_make_tool
def calculate_percent_increase_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        old_value: The baseline numeric value.
        new_value: The new numeric value to compare against *old_value*.

    Returns:
        The raw percent increase.  For example, supplying ``old_value=50`` and
        ``new_value=55`` returns ``10.0``.
    """

    return calculate_percent_increase(old_value, new_value)


# ----------------------- Distractor / non-essential tools --------------------


@_make_tool
def get_total_lease_commitment_tool(year: int) -> float:
    """Return the company’s total lease commitment for the given year.

    This tool is *not* required to answer the target question; it is provided
    solely for realism and potential agent distraction.

    Args:
        year: Fiscal year whose total lease commitment is requested.

    Returns:
        Dollar amount of total lease commitments expressed in *millions* of
        U.S. dollars.
    """

    return get_total_lease_commitment(year)


@_make_tool
def get_performance_share_fair_value_tool(grant_year: int) -> float:
    """Return the grant-date fair value of performance-based shares.

    Args:
        grant_year: Year in which the performance shares were granted.

    Returns:
        Fair value expressed in U.S. dollars per share.
    """

    return get_performance_share_fair_value(grant_year)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    get_expense_category_id_tool,
    list_years_with_expense_tool,
    get_expense_amount_tool,
    get_expenses_for_year_tool,
    calculate_percent_increase_tool,
    # Distractors (harmless to include)
    get_total_lease_commitment_tool,
    get_performance_share_fair_value_tool,
]
