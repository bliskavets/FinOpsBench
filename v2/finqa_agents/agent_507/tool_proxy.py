from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helper functions from *tools_augmented.py* as
*smolagents* Tools so that `agent_runner.py` can import the ``TOOLS`` list and
create a ToolCallingAgent.  Each wrapper is decorated with
``@smolagents.tools.tool`` which auto-generates the JSON schema needed for
function-calling LLMs.  **Every** parameter appearing in a signature must be
properly documented in the docstring – otherwise *smolagents* raises a
DocstringParsingException.  The previous version was missing a description for
``facility_id`` – this file fixes that and double-checks all other wrappers.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_region_codes,
    get_facility_ids_for_region,
    get_facility_type_code,
    list_all_facility_type_codes,
    manufacturing_type_codes,
    count_manufacturing_facilities_in_region,
    total_manufacturing_facility_count,
    count_all_facilities_in_region,
    global_facility_count_including_warehouses,
)

###############################################################################
# Wrapper helpers – each function below is decorated with @_make_tool so that #
# *smolagents* can auto-generate the JSON schemas required for tool calling.  #
###############################################################################


@_make_tool
def list_region_codes_tool() -> List[str]:
    """Return all *active* region codes present in the synthetic database.

    Args:
    Returns:
        A list of region codes such as ``["ASIA", "EU", ...]``.
    """
    return list_region_codes()


@_make_tool
def get_facility_ids_for_region_tool(region_code: str, include_inactive: bool = False) -> List[int]:
    """Retrieve IDs of facilities (plants **and** warehouses) in a region.

    Args:
        region_code: Region identifier (e.g. ``"EU"``).
        include_inactive: If *True*, inactive facilities are also returned.
    Returns:
        A list of integer facility IDs that belong to ``region_code``.
    """
    return get_facility_ids_for_region(region_code, include_inactive)


@_make_tool
def get_facility_type_code_tool(facility_id: int) -> str:  # noqa: D401
    """Return the *facility-type* code for the provided ``facility_id``.

    Args:
        facility_id: The numeric identifier of the facility whose type code
            should be retrieved (e.g. ``42``).
    Returns:
        The facility-type code such as ``"FULLY_INTEGRATED"`` or
        ``"WAREHOUSE_ONLY"``.
    """
    return get_facility_type_code(facility_id)


@_make_tool
def list_all_facility_type_codes_tool() -> List[str]:
    """List every facility-type code present in the database.

    Args:
    Returns:
        A list with **all** facility-type codes (manufacturing as well as
        non-manufacturing).
    """
    return list_all_facility_type_codes()


@_make_tool
def manufacturing_type_codes_tool() -> List[str]:
    """Return the subset of facility-type codes that count as *manufacturing*.

    Args:
    Returns:
        A list like ``["FULLY_INTEGRATED", "MAKE_PACK", "OTHER"]``.
    """
    return manufacturing_type_codes()


@_make_tool
def count_manufacturing_facilities_in_region_tool(region_code: str) -> int:
    """Count manufacturing facilities (warehouses excluded) located in a region.

    Args:
        region_code: Region identifier whose manufacturing sites should be
            counted (e.g. ``"EU"``).
    Returns:
        Number of manufacturing facilities in the region.
    """
    return count_manufacturing_facilities_in_region(region_code)


@_make_tool
def total_manufacturing_facility_count_tool() -> int:
    """Return how many manufacturing facilities the company has world-wide.

    Args:
    Returns:
        Total count of manufacturing facilities (warehouses excluded).
    """
    return total_manufacturing_facility_count()

# ----------------------- Distractor helper wrappers ---------------------------


@_make_tool
def count_all_facilities_in_region_tool(region_code: str) -> int:
    """Count *all* active facilities (manufacturing **and** warehouses) in a region.

    Args:
        region_code: Region whose facilities you wish to count.
    Returns:
        Total number of active facilities in the region.
    """
    return count_all_facilities_in_region(region_code)


@_make_tool
def global_facility_count_including_warehouses_tool() -> int:  # noqa: D401
    """Return the number of *all* active facilities worldwide (warehouses included).

    Args:
    Returns:
        Global count of active facilities – manufacturing sites **plus** warehouses.
    """
    return global_facility_count_including_warehouses()


# ---------------------------------------------------------------------------
# Public tool list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_region_codes_tool,
    get_facility_ids_for_region_tool,
    get_facility_type_code_tool,
    list_all_facility_type_codes_tool,
    manufacturing_type_codes_tool,
    count_manufacturing_facilities_in_region_tool,
    total_manufacturing_facility_count_tool,
    count_all_facilities_in_region_tool,
    global_facility_count_including_warehouses_tool,
]
