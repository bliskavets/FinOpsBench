from __future__ import annotations

"""tool_proxy.py
Wrap the business-logic helpers in ``tools_augmented.py`` with the
``@tool`` decorator from *smolagents* so they can be consumed by
``agent_runner.py``.

The *smolagents* library auto-generates a JSON schema for each tool by
parsing the function’s signature **and** its docstring.  Therefore every
argument appearing in the signature must have a corresponding description
in the *Args* section of the docstring.  Failing to do so raises a
`DocstringParsingException` at import time (exactly what happened in the
traceback you saw).  The docstrings below have been expanded accordingly.
"""

from typing import List

# ---------------------------------------------------------------------------
# Business-logic helpers (talk to the SQLite DB or perform calculations)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_continents,
    list_child_regions,
    get_wholesale_doors_for_region,
    get_retail_doors_for_region,
    get_official_total_wholesale_doors,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Import the smolagents decorator – fall back to a no-op if the package is
# not installed so that this file can be imported in offline environments.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except Exception:  # pragma: no cover – keep offline environments working

    def _make_tool(func=None, **_kwargs):  # type: ignore
        """Fallback decorator that simply returns the original function."""

        if func is None:
            # Decorator used with params (e.g., @_make_tool(**kw)). Ignore them.
            def decorator(f):  # type: ignore
                return f

            return decorator
        return func  # type: ignore


# ---------------------------------------------------------------------------
# Tool definitions – very thin wrappers around the underlying helpers
# ---------------------------------------------------------------------------


@_make_tool
def list_continents_tool() -> List[str]:
    """Return all continent names present in the dataset.

    Returns:
        List[str]: Alphabetically-sorted list of continent names.
    """

    return list_continents()


@_make_tool
def list_child_regions_tool(parent_name: str) -> List[str]:
    """Return the *direct* child regions of ``parent_name`` (case-insensitive).

    Args:
        parent_name (str): Name of a continent or higher-level region.

    Returns:
        List[str]: Names of immediate child regions (one hierarchical level
        below the parent).
    """

    return list_child_regions(parent_name)


@_make_tool
def get_wholesale_doors_for_region_tool(
    region_name: str, *, as_of_date: str = "2014-03-29"
) -> int:
    """Return the wholesale-door count for ``region_name`` on ``as_of_date``.

    Args:
        region_name (str): Region whose wholesale doors are requested, e.g.
            "The Americas".
        as_of_date (str, optional): ISO-formatted date string. Defaults to
            "2014-03-29".

    Returns:
        int: Number of wholesale doors.
    """

    return get_wholesale_doors_for_region(region_name, as_of_date)


@_make_tool
def get_retail_doors_for_region_tool(
    region_name: str, *, as_of_date: str = "2014-03-29"
) -> int:
    """Return the *retail* door count for ``region_name`` on ``as_of_date``.

    Note:
        The current question involves *wholesale* doors; this function is
        mostly a distractor but is exposed for completeness.

    Args:
        region_name (str): Region whose retail doors are requested.
        as_of_date (str, optional): ISO-formatted date string. Defaults to
            "2014-03-29".

    Returns:
        int: Number of retail doors.
    """

    return get_retail_doors_for_region(region_name, as_of_date)


@_make_tool
def get_official_total_wholesale_doors_tool(*, as_of_date: str = "2014-03-29") -> int:
    """Return the *official* worldwide total wholesale-door count.

    Args:
        as_of_date (str, optional): ISO-formatted date string. Defaults to
            "2014-03-29".

    Returns:
        int: Total worldwide wholesale doors disclosed by management.
    """

    return get_official_total_wholesale_doors(as_of_date)


@_make_tool
def compute_percentage_tool(part: int, whole: int, *, round_to_whole: bool = True) -> str:
    """Convert ``part / whole`` into a percentage string.

    Args:
        part (int): Numerator of the percentage calculation.
        whole (int): Denominator of the percentage calculation.
        round_to_whole (bool, optional): If *True* (default) round to the
            nearest whole percent; otherwise return the exact value.

    Returns:
        str: Percentage formatted as a string, e.g., "56%".
    """

    return compute_percentage(part, whole, round_to_whole)


# ---------------------------------------------------------------------------
# The list of tools that `agent_runner.py` expects to import.
# ---------------------------------------------------------------------------

TOOLS = [
    list_continents_tool,
    list_child_regions_tool,
    get_wholesale_doors_for_region_tool,
    get_retail_doors_for_region_tool,
    get_official_total_wholesale_doors_tool,
    compute_percentage_tool,
]
