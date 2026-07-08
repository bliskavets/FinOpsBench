from __future__ import annotations

"""tool_proxy.py
Expose the same helper functions found in *tools_augmented.py* as smolagents
Tool objects so that they can be consumed by the generic *agent_runner.py*
script supplied by the user.

Only a thin wrapper around each function is required – the business logic
already lives in *tools_augmented.py*.  The @_make_tool decorator from
`smolagents.tools` converts plain callables into Tool instances compatible
with the smolagents runtime.
"""

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that operate on the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_grant_types as _list_grant_types,
    get_type_id_by_name as _get_type_id_by_name,
    list_grants_for_year as _list_grants_for_year,
    get_grant_details as _get_grant_details,
    get_vesting_bounds as _get_vesting_bounds,
    # supplementary (potentially distracting) helpers
    get_average_fair_value_for_year as _get_average_fair_value_for_year,
    get_total_fair_value_by_type_for_year as _get_total_fair_value_by_type_for_year,
)

# ---------------------------------------------------------------------------
# Wrap each helper in a smolagents Tool
# ---------------------------------------------------------------------------


@_make_tool
def list_grant_types_tool() -> List[Tuple[int, str]]:
    """Return all available grant‐type IDs together with their names.

    Returns:
        A list of tuples ``(type_id, type_name)`` sorted by ``type_id``.
    """

    return _list_grant_types()


@_make_tool
def get_type_id_by_name_tool(type_name: str) -> int:
    """Translate a grant‐type *name* into its internal numeric ID.

    Args:
        type_name: Human-readable grant-type name, e.g. ``"restricted_stock_and_rsu"``.
    Returns:
        Integer ``type_id`` associated with ``type_name``.
    """

    return _get_type_id_by_name(type_name)


@_make_tool
def list_grants_for_year_tool(year: int) -> List[int]:
    """List all grant IDs that were recorded in a specific fiscal year.

    Args:
        year: Fiscal year (e.g. ``2017``).
    Returns:
        List of integer ``grant_id`` values.
    """

    return _list_grants_for_year(year)


@_make_tool
def get_grant_details_tool(grant_id: int) -> Dict[str, Any]:
    """Retrieve core information for a single grant.

    Args:
        grant_id: Unique identifier of a grant.
    Returns:
        Dictionary with keys:
            • ``grant_year`` (int)
            • ``type_id`` (int)
            • ``fair_value_mil`` (float)
    """

    return _get_grant_details(grant_id)


@_make_tool
def get_vesting_bounds_tool(grant_id: int) -> Tuple[int, int]:
    """Return the lower and upper vesting-period bounds for a grant.

    Args:
        grant_id: Unique identifier of a grant record.
    Returns:
        Tuple ``(low_years, high_years)``.
    """

    return _get_vesting_bounds(grant_id)


# ----------------------- Supplementary / decoy tools -----------------------


@_make_tool
def get_average_fair_value_for_year_tool(year: int) -> float:
    """Compute the average fair value across *all* grants in a given year.

    Args:
        year: Fiscal year (e.g. ``2017``).
    Returns:
        Average ``fair_value_mil`` for the supplied year.
    """

    return _get_average_fair_value_for_year(year)


@_make_tool
def get_total_fair_value_by_type_for_year_tool(year: int, type_name: str) -> float:
    """Return the aggregate fair value for a grant type within a fiscal year.

    Args:
        year: Fiscal year (e.g. ``2017``).
        type_name: Human-readable grant-type name (e.g. ``"performance_shares"``).
    Returns:
        Sum of ``fair_value_mil`` for the specified (year, type) combination.
    """

    return _get_total_fair_value_by_type_for_year(year, type_name)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_grant_types_tool,
    get_type_id_by_name_tool,
    list_grants_for_year_tool,
    get_grant_details_tool,
    get_vesting_bounds_tool,
    # decoys / supplementary helpers
    get_average_fair_value_for_year_tool,
    get_total_fair_value_by_type_for_year_tool,
]
