from __future__ import annotations

"""Proxy module that exposes the public tool wrappers expected by
agent_runner.py.  Each wrapper is decorated with `@tool` from the
*smolagents* library so that the ToolCallingAgent can invoke them.  The
wrappers simply forward the call to the real implementation in
`tools_augmented.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *actual* business-logic functions under private aliases so that
# we can re-export wrappers with the public names required by the prompt.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_containerboard_mills_count as _get_containerboard_mills_count,
    get_corrugated_plants_count as _get_corrugated_plants_count,
    get_corrugated_sheet_plants_count as _get_corrugated_sheet_plants_count,
    list_corrugated_subcategories as _list_corrugated_subcategories,
    add_numbers as _add_numbers,
    # Distractors
    get_total_mills_count as _get_total_mills_count,
    get_warehouses_count as _get_warehouses_count,
)

###############################################################################
#                      Primary (task-relevant) tools                          #
###############################################################################

@_make_tool
def get_containerboard_mills_count() -> int:  # noqa: D401
    """Return the number of containerboard mills owned by the company."""

    return _get_containerboard_mills_count()


@_make_tool
def get_corrugated_plants_count() -> int:  # noqa: D401
    """Return the number of corrugated **plants** owned by the company."""

    return _get_corrugated_plants_count()


@_make_tool
def get_corrugated_sheet_plants_count() -> int:  # noqa: D401
    """Return the number of corrugated **sheet-plants** owned by the company."""

    return _get_corrugated_sheet_plants_count()


@_make_tool
def list_corrugated_subcategories() -> List[str]:  # noqa: D401
    """List every sub-category recorded under the *corrugated* category."""

    return _list_corrugated_subcategories()


@_make_tool
def add_numbers(a: int, b: int) -> int:  # noqa: D401
    """Add two integers and return their sum.

    Args:
        a: First integer.
        b: Second integer.
    Returns:
        The arithmetic sum *a + b*.
    """

    return _add_numbers(a, b)

###############################################################################
#                             Distractor tools                                #
###############################################################################

@_make_tool
def get_total_mills_count() -> int:  # noqa: D401
    """Return the *total* number of mills of **all** types (a red herring)."""

    return _get_total_mills_count()


@_make_tool
def get_warehouses_count() -> int:  # noqa: D401
    """Return the number of corrugated warehouses (irrelevant to the task)."""

    return _get_warehouses_count()

###############################################################################
#                         Aggregate list consumed by runner                   #
###############################################################################

TOOLS = [
    get_containerboard_mills_count,
    get_corrugated_plants_count,
    get_corrugated_sheet_plants_count,
    list_corrugated_subcategories,
    add_numbers,
    # Distractors
    get_total_mills_count,
    get_warehouses_count,
]
