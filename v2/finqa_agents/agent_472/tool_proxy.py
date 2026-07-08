from __future__ import annotations

"""Tool-proxy layer that exposes the functions from `tools_augmented.py`
through the `@_make_tool` decorator used by *smolagents*.

The `agent_runner.py` script expects a module‐level variable called
``TOOLS`` containing a list of decorated callables.  Each callable wraps
one of the *real* helper functions living in `tools_augmented.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_active_segments,
    list_inactive_segments,
    get_owned_facilities_count_for_segment,
    get_total_facilities_count_for_segment,
    get_companywide_owned_facilities_active_only,
    get_companywide_total_facilities_active_only,
    get_companywide_total_facilities_including_inactive,
    get_companywide_owned_facilities_including_inactive,
)

###############################################################################
# Decorated wrappers – these are what the LLM agent can invoke directly
###############################################################################

@_make_tool
def list_active_segments_tool() -> List[str]:
    """Return the names of business segments that are currently *active*.

    These segments are included in the company’s official KPI reporting.
    """

    return list_active_segments()


@_make_tool
def list_inactive_segments_tool() -> List[str]:
    """Return the names of segments that are currently *inactive*.

    Inactive segments are excluded from official KPIs; this function is mainly
    provided as a distraction for the agent.
    """

    return list_inactive_segments()


@_make_tool
def get_owned_facilities_count_for_segment_tool(segment_name: str) -> int:
    """Return the number of **owned** facilities for the given segment.

    Args:
        segment_name: Exact name of the segment to query.
    Returns:
        Integer count of owned facilities in the specified segment.
    """

    return get_owned_facilities_count_for_segment(segment_name)


@_make_tool
def get_total_facilities_count_for_segment_tool(segment_name: str) -> int:
    """Return the **total** facilities (owned + leased) for the given segment.

    Args:
        segment_name: Exact name of the segment to query.
    Returns:
        Integer count of all facilities in the specified segment.
    """

    return get_total_facilities_count_for_segment(segment_name)


@_make_tool
def get_companywide_owned_facilities_active_only_tool() -> int:
    """Return the total *owned* facilities aggregated across *active* segments."""

    return get_companywide_owned_facilities_active_only()


@_make_tool
def get_companywide_total_facilities_active_only_tool() -> int:
    """Return the total facilities (owned + leased) across *active* segments."""

    return get_companywide_total_facilities_active_only()


# -----------------------------  Distractor tools ----------------------------

@_make_tool
def get_companywide_total_facilities_including_inactive_tool() -> int:
    """Return the grand-total facilities count, *including inactive* segments."""

    return get_companywide_total_facilities_including_inactive()


@_make_tool
def get_companywide_owned_facilities_including_inactive_tool() -> int:
    """Return the total *owned* facilities, *including inactive* segments."""

    return get_companywide_owned_facilities_including_inactive()


###############################################################################
# Exported list – imported by `agent_runner.py`
###############################################################################

TOOLS = [
    list_active_segments_tool,
    list_inactive_segments_tool,  # deliberate distraction
    get_owned_facilities_count_for_segment_tool,
    get_total_facilities_count_for_segment_tool,
    get_companywide_owned_facilities_active_only_tool,
    get_companywide_total_facilities_active_only_tool,
    get_companywide_total_facilities_including_inactive_tool,  # distraction
    get_companywide_owned_facilities_including_inactive_tool,  # distraction
]
