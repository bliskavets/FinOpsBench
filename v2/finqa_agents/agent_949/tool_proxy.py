from __future__ import annotations

"""Proxy module that exposes the augmented DB helpers as *smolagents* tools.

The evaluation script `agent_runner.py` expects a variable called ``TOOLS``
containing a **list of callables** that have been decorated with
``@smolagents.tools.tool`` so they can be invoked through the LLM’s tool-calling
API.

Every public function found in ``tools_augmented.py`` is wrapped below with a
thin layer that:
• Adds a docstring (used by *smolagents* to build the JSON schema).
• Keeps the original function signature so type-hints propagate correctly.

If more helper functions are added to *tools_augmented* in the future, simply
repeat the same wrapping pattern and append the wrapper to the ``TOOLS`` list.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_numeric_year_labels_between as _list_numeric_year_labels_between,
    list_all_category_names as _list_all_category_names,
    get_category_identifier as _get_category_identifier,
    get_obligation_amount as _get_obligation_amount,
    compute_range as _compute_range,
    get_all_obligations_for_year as _get_all_obligations_for_year,
    average_obligation_between as _average_obligation_between,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################


@_make_tool
def list_numeric_year_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return numeric year labels within *start_year*–*end_year* (inclusive).

    Args:
        start_year: First year in the interval, e.g. ``2018``.
        end_year:   Last  year in the interval, e.g. ``2020``.

    Returns:
        Sorted list of year-label strings such that
        ``start_year ≤ int(label) ≤ end_year``.
    """
    return _list_numeric_year_labels_between(start_year, end_year)


@_make_tool
def list_all_category_names() -> List[str]:
    """List every obligation category stored in the database.

    Returns:
        Alphabetically-sorted list of category names, e.g.
        ``["asset_retirement", "debt_maturity", …]``.
    """
    return _list_all_category_names()


@_make_tool
def get_category_identifier(category_name: str) -> int:
    """Translate *category_name* to its internal integer identifier.

    Args:
        category_name: Name obtained from ``list_all_category_names``.

    Returns:
        Integer ``category_id`` that can be supplied to other tools.
    """
    return _get_category_identifier(category_name)


@_make_tool
def get_obligation_amount(year_label: str, category_id: int) -> int:
    """Fetch obligation amount (in millions) for a given year & category.

    Args:
        year_label:  Year label such as ``"2019"`` or ``"thereafter"``.
        category_id: Identifier returned by ``get_category_identifier``.

    Returns:
        Amount in millions of USD.
    """
    return _get_obligation_amount(year_label, category_id)


@_make_tool
def compute_range(values: List[int]) -> int:
    """Compute the mathematical range – ``max(values) − min(values)``.

    Args:
        values: Non-empty list of integer values.

    Returns:
        Difference between the maximum and minimum value in *values*.
    """
    return _compute_range(values)


# ---------------------------------------------------------------------------
# Optional / informational helpers (may be useful during chain-of-thought)
# ---------------------------------------------------------------------------


@_make_tool
def get_all_obligations_for_year(year_label: str) -> Dict[str, int]:
    """Return a mapping of every obligation category for *year_label*.

    Args:
        year_label: Year to inspect (e.g. ``"2018"``).

    Returns:
        ``{category_name: amount_in_millions}`` for that year.
    """
    return _get_all_obligations_for_year(year_label)


@_make_tool
def average_obligation_between(
    year_label_start: str, year_label_end: str, category_id: int
) -> float:
    """Average obligation amount across a span of numeric years.

    Args:
        year_label_start: First year in the interval (inclusive).
        year_label_end:   Last year in the interval (inclusive).
        category_id:      Identifier from ``get_category_identifier``.

    Returns:
        Average amount (in millions). Returns ``0.0`` if no matching data.
    """
    return _average_obligation_between(year_label_start, year_label_end, category_id)

###############################################################################
#                              Tool registry                                 #
###############################################################################

TOOLS = [
    list_numeric_year_labels_between,
    list_all_category_names,
    get_category_identifier,
    get_obligation_amount,
    compute_range,
    get_all_obligations_for_year,
    average_obligation_between,
]
