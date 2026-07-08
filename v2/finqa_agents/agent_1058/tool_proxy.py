from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the helper functions defined in *tools_augmented.py*
through HuggingFace's *smolagents* ``@tool`` decorator so that they can be
consumed by ``agent_runner.py``.

Each public function from *tools_augmented.py* is wrapped in order to provide a
richer doc-string (required by smolagents for automatic JSON-schema
generation).  The wrapped callables are gathered in the TOOLS list that
``agent_runner.py`` imports.
"""

from typing import Dict, List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    add as _add,
    get_amount_by_category_and_period as _get_amount_by_category_and_period,
    get_period_breakdown_for_category as _get_period_breakdown_for_category,
    get_total_enforceable_by_period as _get_total_enforceable_by_period,
    get_total_for_category as _get_total_for_category,
    get_total_unenforceable_by_period as _get_total_unenforceable_by_period,
    list_categories as _list_categories,
)

###############################################################################
# Wrapped tool functions
###############################################################################


@_make_tool
def list_categories_tool(enforceable_only: bool = False) -> List[str]:
    """Return category names from the synthetic contractual-obligations DB.

    Args:
        enforceable_only: If **True**, only categories that are legally binding
            contractual obligations are returned.  When **False**, the full set
            (including informational / decoy records) is produced.

    Returns:
        Alphabetically sorted list of category names.
    """

    return _list_categories(enforceable_only=enforceable_only)


@_make_tool
def get_amount_by_category_and_period_tool(category: str, period: str) -> float:
    """Return the amount (in millions USD) for the *category* / *period* tuple.

    Args:
        category: Category name exactly as produced by ``list_categories_tool``.
        period:   One of ``'FY2019'``, ``'FY2020_2021'``, ``'FY2022_2023'`` or
                   ``'After_2023'``.

    Returns:
        Dollar amount (millions) for that specific bucket.
    """

    return _get_amount_by_category_and_period(category=category, period=period)


@_make_tool
def get_total_for_category_tool(category: str) -> float:
    """Return the **total** across all periods for the given category.

    Args:
        category: Category name.

    Returns:
        Aggregate amount in millions of USD.
    """

    return _get_total_for_category(category)


@_make_tool
def get_total_enforceable_by_period_tool(period: str) -> float:
    """Return the sum of *enforceable* obligations for the specified period.

    Args:
        period: One of the recognised period labels – ``'FY2019'``,
            ``'FY2020_2021'``, ``'FY2022_2023'`` or ``'After_2023'``.

    Returns:
        Aggregate amount (millions USD) considering *only* enforceable
        categories.
    """

    return _get_total_enforceable_by_period(period)


@_make_tool
def get_total_unenforceable_by_period_tool(period: str) -> float:
    """Return the sum of *unenforceable* (decoy) obligations for the period.

    Args:
        period: One of the recognised period labels.

    Returns:
        Aggregate amount (millions USD) for non-enforceable categories.
    """

    return _get_total_unenforceable_by_period(period)


@_make_tool
def get_period_breakdown_for_category_tool(category: str) -> Dict[str, float]:
    """Return a mapping *period → amount* for the specified category.

    Args:
        category: Category name.

    Returns:
        Dictionary whose keys are period strings and values are amounts
        expressed in millions of USD.
    """

    return _get_period_breakdown_for_category(category)


@_make_tool
def add_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: Iterable of numeric values (``int`` or ``float``).

    Returns:
        Floating-point sum of the elements.
    """

    return _add(values)  # type: ignore[arg-type]


###############################################################################
# List of tool callables to be imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_categories_tool,
    get_amount_by_category_and_period_tool,
    get_total_for_category_tool,
    get_total_enforceable_by_period_tool,
    get_total_unenforceable_by_period_tool,
    get_period_breakdown_for_category_tool,
    add_tool,
]
