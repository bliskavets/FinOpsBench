from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose high-level helpers from *tools_augmented.py* as smolagents-compatible
Tool objects so that `agent_runner.py` can simply import `TOOLS`.

Each wrapper is a very thin shim around the real implementation; the sole
purpose is to attach the @_make_tool decorator which converts a plain Python
function into a smolagents `Tool`.  Docstrings follow the Google-style format
so that smolagents can auto-generate JSON schemas for tool arguments.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific implementations (already written elsewhere) ----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_groups,
    list_available_years,
    list_components_in_group,
    get_component_description,
    get_aoci_value,
    get_total_aoci_for_group,
    compute_group_net_change,
    get_total_aoci_all_groups,
)

# ---------------------------------------------------------------------------
# Wrapper functions (decorate each helper so smolagents can call it) ---------
# ---------------------------------------------------------------------------


@_make_tool
def list_groups_tool() -> List[Tuple[str, str]]:
    """List all high-level AOCI groups in the database.

    Returns:
        A list of `(group_code, group_name)` tuples sorted alphabetically by
        `group_code`.
    """

    return list_groups()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return distinct fiscal years for which AOCI data exist.

    Returns:
        A sorted list of integer years (e.g., `[2012, 2013, …]`).
    """

    return list_available_years()


@_make_tool
def list_components_in_group_tool(group_code: str) -> List[Tuple[str, str]]:
    """List component codes belonging to a specific group.

    Args:
        group_code: Short identifier of the group (e.g., "DMS").

    Returns:
        A list of `(component_code, component_name)` tuples sorted by
        `component_code`.
    """

    return list_components_in_group(group_code)


@_make_tool
def get_component_description_tool(component_code: str) -> str:
    """Retrieve the human-readable description for a component code.

    Args:
        component_code: Code obtained via `list_components_in_group_tool`.

    Returns:
        Full descriptive name of the component.
    """

    return get_component_description(component_code)


@_make_tool
def get_aoci_value_tool(year: int, component_code: str) -> int:
    """Fetch the AOCI amount for a single component in a given year.

    Args:
        year:  Fiscal year (e.g., `2017`).
        component_code: Component code whose value is needed.

    Returns:
        Amount expressed in *thousands* of U.S. dollars.
    """

    return get_aoci_value(year, component_code)


@_make_tool
def get_total_aoci_for_group_tool(year: int, group_code: str) -> int:
    """Sum all component amounts for `group_code` in `year`.

    Args:
        year:       Fiscal year (e.g., `2017`).
        group_code: High-level group identifier (e.g., "DMS").

    Returns:
        Aggregated amount in thousands of U.S. dollars.
    """

    return get_total_aoci_for_group(year, group_code)


@_make_tool
def compute_group_net_change_tool(start_year: int, end_year: int, group_code: str) -> int:
    """Compute net change between two year-end balances for a group.

    Args:
        start_year: Earlier fiscal year (e.g., `2014`).
        end_year:   Later fiscal year  (e.g., `2017`).
        group_code: AOCI group identifier (e.g., "DMS").

    Returns:
        `(total_end_year) – (total_start_year)` in thousands of dollars.
    """

    return compute_group_net_change(start_year, end_year, group_code)


@_make_tool
def get_total_aoci_all_groups_tool(year: int) -> Dict[str, int]:
    """Return aggregated AOCI totals for every group in a given year.

    Args:
        year: Fiscal year of interest.

    Returns:
        Mapping `{group_code: total_amount}` (amounts in thousands USD).
    """

    return get_total_aoci_all_groups(year)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py* ----------------------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_groups_tool,
    list_available_years_tool,
    list_components_in_group_tool,
    get_component_description_tool,
    get_aoci_value_tool,
    get_total_aoci_for_group_tool,
    compute_group_net_change_tool,
    get_total_aoci_all_groups_tool,
]
