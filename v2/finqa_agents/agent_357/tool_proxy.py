from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the *exact same* public API that exists in
``tools_augmented.py`` but in a format that is compatible with the
HuggingFace *smolagents* framework used in ``agent_runner.py``.

Each function in ``TOOLS`` is a thin wrapper around the underlying
implementation.  The wrapper does **not** add any new logic – it only:

1. Re-exports the functionality under a new name ending in ``_tool`` so that
   we can keep the original helper untouched.
2. Decorates the wrapper with ``@_make_tool`` so that *smolagents* can
   automatically generate the JSON-schema and invoke it at runtime.

The list ``TOOLS`` is what ``agent_runner.py`` imports and hands to the
``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
# Wrapper functions – minimal pass-through to the real implementation        ###
###############################################################################


@_make_tool
def list_all_category_names_tool() -> List[str]:
    """Return every category name stored in the finance database.

    Returns:
        List[str]: Alphabetically sorted category names.
    """

    return _t.list_all_category_names()


@_make_tool
def filter_categories_by_keyword_tool(keyword: str) -> List[str]:
    """Return category names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to search for.

    Returns:
        List[str]: Matching category names.
    """

    return _t.filter_categories_by_keyword(keyword)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable category into its internal identifier.

    Args:
        category_name (str): Exact category name.

    Returns:
        int: Numeric primary key from ``categories``.
    """

    return _t.get_category_id(category_name)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Convert a calendar year (e.g., 2013) to its internal identifier.

    Args:
        calendar_year (int): Four-digit calendar year.

    Returns:
        int: Numeric primary key from ``years``.
    """

    return _t.get_year_id(calendar_year)


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List all calendar years for which *category_name* has data.

    Args:
        category_name (str): Exact category name.

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return _t.list_years_for_category(category_name)


@_make_tool
def get_amount_by_ids_tool(category_id: int, year_id: int) -> float:
    """Return the amount (in millions) for the specified IDs.

    Args:
        category_id (int): Category primary key.
        year_id (int): Year primary key.

    Returns:
        float: Amount in millions of USD.
    """

    return _t.get_amount_by_ids(category_id, year_id)


@_make_tool
def compute_absolute_change_by_ids_tool(category_id: int, year_id_a: int, year_id_b: int) -> float:
    """Return the absolute change, in millions, between two years for one category.

    Args:
        category_id (int): Category primary key.
        year_id_a (int): First year identifier.
        year_id_b (int): Second year identifier.

    Returns:
        float: |amount(year_id_b) – amount(year_id_a)| (millions).
    """

    return _t.compute_absolute_change_by_ids(category_id, year_id_a, year_id_b)


###############################################################################
# Public list imported by agent_runner.py                                    ###
###############################################################################

TOOLS = [
    list_all_category_names_tool,
    filter_categories_by_keyword_tool,
    get_category_id_tool,
    get_year_id_tool,
    list_years_for_category_tool,
    get_amount_by_ids_tool,
    compute_absolute_change_by_ids_tool,
]
