from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A lightweight wrapper that exposes the *exact* same tools as those available
in ``tools_augmented.py`` but in the format expected by *smolagents*.

The ``agent_runner.py`` script simply does::

    from tool_proxy import TOOLS

so we only need to provide:
1.   The six tool-wrapper functions, each decorated with
     ``@smolagents.tools.tool`` so that *smolagents* can inspect the JSON
     schema and trigger function-calling.
2.   A public list ``TOOLS`` that contains the wrappers in whatever order we
     prefer (order is not important to *smolagents*).  

These wrappers are *thin* – they simply forward the call to the underlying
implementation housed in ``tools_augmented.py``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

# ---------------------------------------------------------------------------
# Domain-specific implementations (imported from our synthetic toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_property_types,
    search_property_types,
    count_included_properties,
    total_included_properties,
    count_all_properties_for_type,
    acquisition_year_histogram,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def list_property_types_tool() -> List[str]:
    """Return every property-type name stored in the database."""

    return list_property_types()


@_make_tool
def search_property_types_tool(keyword: str) -> List[str]:
    """Search for property types that contain the given keyword (case-insensitive).

    Args:
        keyword: Substring to search for (e.g., "outpatient").

    Returns:
        Alphabetically-sorted list of matching property-type names.
    """

    return search_property_types(keyword)


@_make_tool
def count_included_properties_tool(property_type: str, year: int = 2016) -> int:
    """Count *included* properties for a given type and fiscal year.

    Args:
        property_type: Canonical property-type label (e.g., "outpatient medical").
        year: Fiscal year. Defaults to 2016.

    Returns:
        Number of properties that belong to *property_type* **and** are flagged
        as *included* for the requested year.
    """

    return count_included_properties(property_type, year)


@_make_tool
def total_included_properties_tool(year: int = 2016) -> int:
    """Return the total number of *included* properties across all types for *year*.

    Args:
        year: Fiscal year. Defaults to 2016.

    Returns:
        Consolidated property count for the specified year.
    """

    return total_included_properties(year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal plan       #
# ---------------------------------------------------------------------------

@_make_tool
def count_all_properties_for_type_tool(property_type: str) -> int:
    """Count *all* properties of a given type, ignoring inclusion flags & years.

    Args:
        property_type: Canonical property-type label.

    Returns:
        Raw number of rows in the *properties* table for the specified type.
    """

    return count_all_properties_for_type(property_type)


@_make_tool
def acquisition_year_histogram_tool(property_type: str) -> List[Tuple[int, int]]:
    """Return a histogram of acquisition years for the given property type.

    Args:
        property_type: Canonical property-type label.

    Returns:
        List of tuples ``(acquisition_year, count)`` sorted ascending by year.
    """

    return acquisition_year_histogram(property_type)


###############################################################################
#                             PUBLIC TOOL LIST                                #
###############################################################################

TOOLS = [
    list_property_types_tool,
    search_property_types_tool,
    count_included_properties_tool,
    total_included_properties_tool,
    count_all_properties_for_type_tool,
    acquisition_year_histogram_tool,
]
