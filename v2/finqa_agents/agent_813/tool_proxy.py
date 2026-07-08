from __future__ import annotations
"""tool_proxy.py – *smolagents*-compatible wrappers around helpers defined in
`tools_augmented.py`.

`agent_runner.py` imports the variable ``TOOLS`` from this module and passes it
into `smolagents.ToolCallingAgent`.  Each function therefore **must** be
decorated with `@smolagents.tools.tool` so that *smolagents* can extract a JSON
schema from its docstring.  The docstrings *have* to follow a Google-style
format and list *all* parameters explicitly – otherwise schema generation will
fail (see the earlier traceback).
"""

from typing import List

# ---------------------------------------------------------------------------
# Domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_components,
    list_segments_for_year,
    list_years_for_segment,
    get_component_square_footage,
    get_segment_total_square_footage,
    compute_company_total_for_year,
    compute_utilisation_index,  # deliberately irrelevant but exposed
)

# Smolagents decorator that transforms a Python function into a Tool object
from smolagents.tools import tool as _make_tool

###############################################################################
# Individual tool wrappers                                                    #
###############################################################################


@_make_tool
def list_components_tool() -> List[str]:
    """Return the canonical list of floor-space components.

    Returns:
        List[str]: Exactly ``["owned", "leased", "gov_owned"]``.
    """

    return list_components()


@_make_tool
def list_segments_for_year_tool(year: int) -> List[str]:
    """List business segments that have any floor-space data for a given year.

    Args:
        year (int): Fiscal year of interest (e.g., ``2013``).

    Returns:
        List[str]: Alphabetically sorted segment names that are active in
            *year*.
    """

    return list_segments_for_year(year)


@_make_tool
def list_years_for_segment_tool(segment: str) -> List[int]:
    """List all fiscal years for which *segment* has recorded floor-space data.

    Args:
        segment (str): Business-segment name (case-insensitive, e.g.,
            "Missiles and Fire Control").

    Returns:
        List[int]: Sorted list of years such as ``[2012, 2013, 2014]``.
    """

    return list_years_for_segment(segment)


@_make_tool
def get_component_square_footage_tool(segment: str, year: int, component: str) -> float:
    """Retrieve the square-footage (in millions) for a single component.

    Args:
        segment (str): Name of the business segment.
        year (int): Fiscal year.
        component (str): One of the canonical values – ``"owned"``,
            ``"leased"`` or ``"gov_owned"``.

    Returns:
        float: Square-footage (millions) for *(segment, year, component)*.
    """

    return get_component_square_footage(segment, year, component)


@_make_tool
def get_segment_total_square_footage_tool(segment: str, year: int) -> float:
    """Return *total* square-footage for a segment in a given year.

    This convenience helper internally sums the three sub-components
    (``owned``, ``leased``, ``gov_owned``).  It replicates the logic that an
    agent could perform manually using ``get_component_square_footage``.

    Args:
        segment (str): Business-segment name for which the total should be
            calculated.
        year (int): Fiscal year (e.g., ``2013``).

    Returns:
        float: Total square-footage (in millions) for *segment* in *year*.
    """

    return get_segment_total_square_footage(segment, year)


@_make_tool
def compute_company_total_for_year_tool(year: int) -> float:
    """Return the aggregate company-wide floor-space for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Aggregate square-footage (in millions) across *all* segments
        for the specified year.
    """

    return compute_company_total_for_year(year)


@_make_tool
def compute_utilisation_index_tool(segment: str, year: int) -> float:
    """Return a fabricated utilisation KPI (included mainly as distraction).

    Args:
        segment (str): Business-segment name.
        year (int): Fiscal year.

    Returns:
        float: A synthetic, dimensionless utilisation index.
    """

    return compute_utilisation_index(segment, year)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_components_tool,
    list_segments_for_year_tool,
    list_years_for_segment_tool,
    get_component_square_footage_tool,
    get_segment_total_square_footage_tool,
    compute_company_total_for_year_tool,
    compute_utilisation_index_tool,  # deliberately irrelevant
]
