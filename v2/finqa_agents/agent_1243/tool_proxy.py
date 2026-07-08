from __future__ import annotations

"""
-------------------------------------------------------------------------------
tool_proxy.py
-------------------------------------------------------------------------------
Glue-code that adapts the low-level helper functions in *tools_augmented.py*
into *smolagents*-compatible tools.  The agent_runner.py script simply imports
`TOOLS` from here and feeds it to a ToolCallingAgent.

IMPORTANT:  The @_make_tool decorator from *smolagents* automatically converts
Python call-signatures + docstrings into JSON schema that the LLM relies on to
invoke the tools correctly.  Therefore **every argument** in a wrapped
function **must be documented** in the docstring, otherwise an exception is
raised at import time.  The previous version was missing these per-arg
sections – this revision fixes that.
-------------------------------------------------------------------------------
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw domain helpers (not yet wrapped)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_years,
    get_latest_reporting_year,
    list_segments,
    list_membership_types,
    get_membership_count,
    get_total_membership_for_segment,
    calculate_percentage,
    get_random_historical_count,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each exported via @_make_tool so it is usable by the agent
# ---------------------------------------------------------------------------


@_make_tool
def list_reporting_years_tool() -> List[int]:
    """Return a sorted list of all distinct reporting years present in the data.

    Args:
        None
    Returns:
        A sorted list of integer years for which membership data exists.
    """

    return list_reporting_years()


@_make_tool
def get_latest_reporting_year_tool() -> int:
    """Return the most recent reporting year present in the data.

    Args:
        None
    Returns:
        The maximum (latest) year available in the dataset.
    """

    return get_latest_reporting_year()


@_make_tool
def list_segments_tool() -> List[str]:
    """List all product-segment names present in the dataset.

    Args:
        None
    Returns:
        A list of segment names such as ``"commercial_medical"``.
    """

    return list_segments()


@_make_tool
def list_membership_types_tool() -> List[str]:
    """List all membership-type categories available in the dataset.

    Args:
        None
    Returns:
        A list of strings like ``"fully_insured"``, ``"aso"`` and ``"total"``.
    """

    return list_membership_types()


@_make_tool
def get_membership_count_tool(membership_type: str, segment: str, year: int) -> int:
    """Return the member count for a given (membership_type, segment, year).

    Args:
        membership_type: Membership-type label (e.g. ``"fully_insured"``).
        segment:         Product segment (e.g. ``"commercial_medical"``).
        year:            Reporting / fiscal year to query (e.g. ``2008``).

    Returns:
        The number of members (int) for the specified tuple.
    """

    return get_membership_count(membership_type, segment, year)


@_make_tool
def get_total_membership_for_segment_tool(segment: str, year: int) -> int:
    """Return the *total* membership count for a given segment/year.

    Args:
        segment: Product segment name.
        year:    Reporting year.

    Returns:
        Total membership count (int) where membership_type == ``"total"``.
    """

    return get_total_membership_for_segment(segment, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute (part / whole)·100 and format the result as a percentage string.

    Args:
        part:      Numerator value.
        whole:     Denominator value – must be non-zero.
        precision: Number of decimal places to include (default 2).

    Returns:
        A string such as ``"54.23%"`` with the requested precision.
    """

    return calculate_percentage(part, whole, precision)


# ---------------------------------------------------------------------------
# Distraction / supplementary tool – not required for the optimal plan
# ---------------------------------------------------------------------------


@_make_tool
def get_random_historical_count_tool(membership_type: str) -> int:
    """Return an arbitrary historical membership count (mainly a decoy).

    Args:
        membership_type: The membership-type label for which to fetch a random
            historical value.

    Returns:
        A (possibly irrelevant) membership count as ``int``.
    """

    return get_random_historical_count(membership_type)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_reporting_years_tool,
    get_latest_reporting_year_tool,
    list_segments_tool,
    list_membership_types_tool,
    get_membership_count_tool,
    get_total_membership_for_segment_tool,
    calculate_percentage_tool,
    get_random_historical_count_tool,  # decoy
]
