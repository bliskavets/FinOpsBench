from __future__ import annotations

"""tool_proxy.py

Thin *smolagents* wrappers around the domain-specific helper functions defined
in `tools_augmented.py`.  The wrappers do **not** add any new logic – they
simply expose the original helpers through the `@_make_tool` decorator so that
`agent_runner.py` (or any other *smolagents* pipeline) can call them.

Every public helper in `tools_augmented.py` is mirrored here, which means the
agent has access to the exact same tool-set as if it had imported the helpers
直接.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_obligation_categories,
    find_obligation_categories,
    get_category_id,
    get_obligation_total_by_category,
    get_total_contractual_obligations,
    get_yearly_breakdown,
    get_dummy_operating_expense,
    compute_percentage,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_all_obligation_categories_tool() -> List[str]:
    """Return an alphabetically-sorted list of **all** obligation-category
    names stored in the database.

    Returns:
        List[str]: Every category name, regardless of type.
    """

    return list_all_obligation_categories()


@_make_tool
def find_obligation_categories_tool(keyword: str) -> List[str]:
    """Fuzzy search the obligation-category names.

    Args:
        keyword: Sub-string (case-insensitive) that must appear in the category
            name, e.g. ``"operating leases"``.

    Returns:
        List[str]: Category names whose label contains ``keyword``.
    """

    return find_obligation_categories(keyword)


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Resolve a category name to its internal numeric identifier.

    Args:
        category_name: Exact category label as stored in the DB.

    Returns:
        The corresponding ``category_id`` or ``None`` if the name does not
        exist.
    """

    return get_category_id(category_name)


@_make_tool
def get_obligation_total_by_category_tool(category_name: str) -> Optional[float]:
    """Fetch the *pre-aggregated* total amount for a given category.

    Args:
        category_name: Exact obligation category.

    Returns:
        Total amount (in *millions* of USD) or ``None`` if the category is not
        found.
    """

    return get_obligation_total_by_category(category_name)


@_make_tool
def get_total_contractual_obligations_tool() -> Optional[float]:
    """Return the overall total of *all* contractual obligations.

    Returns:
        Amount in millions of USD, or ``None`` if unavailable.
    """

    return get_total_contractual_obligations()


@_make_tool
def get_yearly_breakdown_tool(category_name: str) -> Dict[str, float]:
    """Return the period-by-period amounts for the specified category.

    Args:
        category_name: Exact obligation category.

    Returns:
        Mapping such as ``{"2012": 31.0, "2013-14": 63.0, ...}`` (amounts are
        in millions of USD).
    """

    return get_yearly_breakdown(category_name)


@_make_tool
def get_dummy_operating_expense_tool(expense_name: str) -> Optional[Dict[str, float]]:
    """Retrieve *irrelevant* projected operating-expense figures.

    Included mainly as a decoy; **not** required for solving the target task.

    Args:
        expense_name: Name of the dummy expense line.

    Returns:
        Dict mapping years to projected amounts, or ``None`` if the expense
        does not exist.
    """

    return get_dummy_operating_expense(expense_name)


@_make_tool
def compute_percentage_tool(part: float, whole: float, round_to_int: bool = True) -> str:
    """Compute what percentage *part* is of *whole*.

    Args:
        part: Numerator.
        whole: Denominator.
        round_to_int: If ``True`` (default) round to the nearest integer.

    Returns:
        Percentage formatted with a trailing "%" (e.g. ``"42%"``).
    """

    return compute_percentage(part, whole, round_to_int)

###############################################################################
# Public export: list of tools available to the agent                         #
###############################################################################

TOOLS = [
    list_all_obligation_categories_tool,
    find_obligation_categories_tool,
    get_category_id_tool,
    get_obligation_total_by_category_tool,
    get_total_contractual_obligations_tool,
    get_yearly_breakdown_tool,
    get_dummy_operating_expense_tool,
    compute_percentage_tool,
]

__all__ = ["TOOLS"]