from __future__ import annotations

"""tool_proxy.py – exposes the domain helpers as *smolagents*-compatible tools

The runner script (agent_runner.py) expects a module-level variable called
`TOOLS` that contains an *ordered* list of `smolagents.Tool` objects.  We build
those objects by wrapping the low-level helper functions found in
`tools_augmented.py` with the `@_make_tool` decorator shipped with
`smolagents`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_facility_types,
    is_type_in_scope,
    get_facility_count_for_type,
    list_all_categories,
    get_facility_count_by_category,
    get_average_capacity_for_type,
    get_random_facility_code,
)

###############################################################################
#                               ─── WRAPPERS ───                              #
# Each wrapper only forwards to its counterpart from `tools_augmented`, but    #
# we add a Google-style docstring so *smolagents* can auto-generate a JSON     #
# schema for tool invocation without choking on missing/ambiguous metadata.    #
###############################################################################

@_make_tool
def list_all_facility_types_tool() -> List[str]:
    """Return every facility-type string that exists in the database.

    Returns:
        List[str]: A list of raw `type_name` strings (e.g. ``["Liquids Terminal",
        "Bulk Terminal", ...]``).
    """

    return list_all_facility_types()


@_make_tool
def is_type_in_scope_tool(type_name: str) -> bool:
    """Tell whether *type_name* should be counted in headline metrics.

    Args:
        type_name: Facility-type label (case-insensitive).

    Returns:
        bool: ``True`` if the type is flagged as *in-scope*; otherwise ``False``.
    """

    return is_type_in_scope(type_name)


@_make_tool
def get_facility_count_for_type_tool(type_name: str) -> int:
    """Return the number of individual facilities that belong to *type_name*.

    Args:
        type_name: Facility-type label whose count is desired (case-insensitive).

    Returns:
        int: Count of facilities of the requested type.
    """

    return get_facility_count_for_type(type_name)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not strictly required for the optimal
# reasoning path, but we expose them so the agent has the *option* to explore
# them (and because the system prompt enumerates them).
# ---------------------------------------------------------------------------

@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return the names of the high-level facility *categories*.

    Returns:
        List[str]: Category names such as ``["Storage", "Vessel", ...]``.
    """

    return list_all_categories()


@_make_tool
def get_facility_count_by_category_tool(category_name: str, include_out_of_scope: bool = False) -> int:
    """Aggregate facility counts for *category_name*.

    Args:
        category_name: Category label (e.g. ``"Storage"``).
        include_out_of_scope: If ``True`` count *all* facility types in the
            category; if ``False`` (default) count only in-scope types.

    Returns:
        int: Total facility count that matches the criteria.
    """

    return get_facility_count_by_category(category_name, include_out_of_scope)


@_make_tool
def get_average_capacity_for_type_tool(type_name: str) -> Optional[float]:
    """Return the mean capacity (in MMBbl) stored for *type_name*.

    Args:
        type_name: Facility-type label.

    Returns:
        Optional[float]: Average capacity in millions of barrels, or ``None`` if
        no capacity numbers are stored for this type.
    """

    return get_average_capacity_for_type(type_name)


@_make_tool
def get_random_facility_code_tool(type_name: str) -> str:
    """Return a random `facility_code` belonging to *type_name* (debug helper).

    Args:
        type_name: Facility-type label.

    Returns:
        str: A randomly selected facility code.
    """

    return get_random_facility_code(type_name)


# ---------------------------------------------------------------------------
# Public export – this is what `agent_runner.py` imports
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_facility_types_tool,
    is_type_in_scope_tool,
    get_facility_count_for_type_tool,
    # supplementary tools
    list_all_categories_tool,
    get_facility_count_by_category_tool,
    get_average_capacity_for_type_tool,
    get_random_facility_code_tool,
]