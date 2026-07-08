from __future__ import annotations

"""tool_proxy.py – SmolAgents tool-wrapper for the *airline-employment* scenario
-------------------------------------------------------------------------------
Each public function from ``tools_augmented.py`` is wrapped with the
``@_make_tool`` decorator so that HuggingFace’s *smolagents* library can
expose it to the LLM.  The wrapped callables are collected in the ``TOOLS``
list which is imported by ``agent_runner.py``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Low-level business logic (raw helper functions – *not* decorated)          
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_employee_categories,
    list_divisions,
    get_headcount,
    get_headcounts_for_category,
    is_category_included,
    get_division_total,
    # Distractors ↓
    list_aircraft_types,
    get_units_for_aircraft,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – provide full docstrings so *smolagents* can build schemas  
# ---------------------------------------------------------------------------

@_make_tool
def list_employee_categories_tool(include_noise: bool = False) -> List[str]:
    """Return the names of employee categories.

    Args:
        include_noise: If ``True`` the output also contains categories that are
            *not* part of the official employee totals (e.g. interns,
            contractors).  Defaults to ``False`` so that only official
            categories are returned.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_employee_categories(include_noise)


@_make_tool
def list_divisions_tool() -> List[str]:
    """Return the airline’s operating divisions.

    Args:
    Returns:
        A list of division names such as ``"mainline operations"``.
    """
    return list_divisions()


@_make_tool
def get_headcount_tool(category: str, division: str) -> int:
    """Return the head-count for *category* within *division*.

    Args:
        category: Job category, e.g. ``"passenger service personnel"``.
        division: Operating division name, e.g. ``"mainline operations"``.

    Returns:
        Number of employees for the requested *(category, division)* pair.
    """
    return get_headcount(category, division)


@_make_tool
def get_headcounts_for_category_tool(category: str) -> List[Tuple[str, int]]:
    """Return head-counts across all divisions for a job category.

    Args:
        category: Job category to query.

    Returns:
        A list of ``(division, headcount)`` tuples ordered by division name.
    """
    return get_headcounts_for_category(category)


@_make_tool
def is_category_included_tool(category: str) -> bool:
    """Check whether *category* is included in official employee totals.

    Args:
        category: Job category to check.

    Returns:
        ``True`` if the category is part of the official totals, otherwise
        ``False``.
    """
    return is_category_included(category)


@_make_tool
def get_division_total_tool(division: str, include_noise: bool = False) -> int:
    """Return the total employee count for a division.

    Args:
        division: Division name.
        include_noise: If ``True`` noise categories (interns, contractors, …)
            are included in the sum.  Defaults to ``False``.

    Returns:
        Total number of employees in the specified division.
    """
    return get_division_total(division, include_noise)


# ---------------------------  Distractor tools  --------------------------- #

@_make_tool
def list_aircraft_types_tool() -> List[str]:
    """Return aircraft types in the company’s fleet (distractor).

    Args:
    Returns:
        A list of aircraft type names (irrelevant to the HR task).
    """
    return list_aircraft_types()


@_make_tool
def get_units_for_aircraft_tool(aircraft_type: str) -> int:
    """Return how many units of a specific aircraft type the airline operates.

    Args:
        aircraft_type: Name of the aircraft type, e.g. ``"Boeing 737"``.

    Returns:
        Integer count of aircraft units for the requested type.
    """
    return get_units_for_aircraft(aircraft_type)

# ---------------------------------------------------------------------------
#  Public export – list of tool objects available to the agent               
# ---------------------------------------------------------------------------

TOOLS = [
    list_employee_categories_tool,
    list_divisions_tool,
    get_headcount_tool,
    get_headcounts_for_category_tool,
    is_category_included_tool,
    get_division_total_tool,
    # Distractors ↓
    list_aircraft_types_tool,
    get_units_for_aircraft_tool,
]
