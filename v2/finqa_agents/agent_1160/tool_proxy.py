from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This file exposes the same high-level helpers defined in *tools_augmented.py*
as *smolagents* compatible "Tool" objects so that they can be consumed by
``agent_runner.py`` (or any other script that relies on the ``TOOLS`` global).

Each wrapper is a very thin layer around the underlying helper – it merely
forwards the positional / keyword arguments – but gives us the benefit of the
``@tool`` decorator which converts ordinary Python callables into *Tool*
instances understood by the *smolagents* runtime.
"""

from typing import Any, Dict, List

from tools_augmented import (
    get_debt_amount,
    get_debt_amounts_for_category,
    get_debt_note,
    get_top_n_categories_by_year,
    list_all_debt_categories,
    list_available_years,
)

from smolagents.tools import tool as _make_tool  # alias for readability

###############################################################################
# Core tools – essential for answering the ratio question
###############################################################################


@_make_tool
def list_all_debt_categories_tool() -> List[str]:
    """Return every debt category name that exists in the synthetic database."""

    return list_all_debt_categories()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *any* debt data exist in the DB."""

    return list_available_years()


@_make_tool
def get_debt_amount_tool(category_name: str, year: int) -> int:
    """Return the debt amount (in **millions of USD**) for a given category/year.

    Args:
        category_name: Exact debt category label (e.g., "Junior Subordinated Debt").
        year: Calendar year of interest (e.g., 2007).
    Returns:
        Debt amount expressed in millions of dollars.
    """

    return get_debt_amount(category_name, year)


@_make_tool
def get_debt_amounts_for_category_tool(category_name: str) -> List[Dict[str, int]]:
    """Return the chronological series of debt amounts for the specified category.

    Args:
        category_name: Exact debt category label.
    Returns:
        A list of ``{"year": int, "amount_million": int}`` dictionaries ordered by year.
    """

    return get_debt_amounts_for_category(category_name)


@_make_tool
def get_top_n_categories_by_year_tool(year: int, n: int = 3) -> List[Dict[str, Any]]:
    """Return the *n* largest debt categories for the requested year.

    Primarily included as a distraction / additional capability; **not** needed
    for the optimal solution but exposed here for completeness.

    Args:
        year: Calendar year of interest.
        n: Number of categories to return (default = 3).
    Returns:
        List of dictionaries with keys ``category`` and ``amount_million``.
    """

    return get_top_n_categories_by_year(year, n)


@_make_tool
def get_debt_note_tool(category_name: str) -> str:
    """Return a descriptive note attached to the specified debt category.

    Mostly background noise; rarely required for quantitative tasks.

    Args:
        category_name: Exact debt category label.
    Returns:
        Free-text note string (may be empty).
    """

    return get_debt_note(category_name)


###############################################################################
# Public export – the list imported by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_all_debt_categories_tool,
    list_available_years_tool,
    get_debt_amount_tool,
    get_debt_amounts_for_category_tool,
    get_top_n_categories_by_year_tool,
    get_debt_note_tool,
]

__all__ = ["TOOLS"]