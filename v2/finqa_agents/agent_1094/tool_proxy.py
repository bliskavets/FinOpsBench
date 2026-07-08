from __future__ import annotations

"""tool_proxy.py – exposes the *domain* helpers from tools_augmented.py as
smolagents compatible tools so that agent_runner.py can import them.

Each public function in tools_augmented.py that may be useful to a reasoning
agent is re-exported through a thin wrapper decorated with
`@smolagents.tools.tool` (aliased here as `_make_tool`).  The wrapper only
forwards the call but provides a rich docstring so that *smolagents* can derive
an appropriate JSON schema for tool-calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* business-logic helpers (read-only DB queries, etc.).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_report_years,
    list_company_segments,
    get_total_customers_for_segment,
    get_population_served_millions_for_segment,
    list_states,
    get_state_level_customers,
    get_segment_revenue_millions,
)

###############################################################################
#                            WRAPPER  DEFINITIONS
###############################################################################


@_make_tool
def list_available_report_years_tool() -> List[int]:
    """Return every fiscal year for which at least one company-level segment
    summary exists.

    Args:
        None
    Returns:
        List[int]: Sorted list of fiscal years (ascending).
    """

    return list_available_report_years()


@_make_tool
def list_company_segments_tool(year: int) -> List[str]:
    """Given a fiscal *year*, return the names of all company segments that have
    a summary row for that year.

    Args:
        year (int): Fiscal year of interest (e.g., 2014).
    Returns:
        List[str]: Segment identifiers such as "regulated_businesses".
    """

    return list_company_segments(year)


@_make_tool
def get_total_customers_for_segment_tool(year: int, segment_name: str) -> int:
    """Return the *total* number of customers for the specified company
    *segment* in the given *year*.

    Args:
        year (int): Fiscal year (e.g., 2014).
        segment_name (str): Segment identifier (e.g., "regulated_businesses").
    Returns:
        int: Customer count.
    """

    return get_total_customers_for_segment(year, segment_name)


@_make_tool
def get_population_served_millions_for_segment_tool(year: int, segment_name: str) -> float:
    """Return the estimated population served, in *millions*, for the specified
    company segment and year.

    Args:
        year (int): Fiscal year.
        segment_name (str): Segment identifier.
    Returns:
        float: Population served (millions of people).
    """

    return get_population_served_millions_for_segment(year, segment_name)


# ------------------------------- Decoy tools ---------------------------------
# These are not strictly required for the optimal reasoning path but are
# included to replicate the full toolset available in the environment.
# -----------------------------------------------------------------------------


@_make_tool
def list_states_tool() -> List[str]:
    """Return the list of U.S. state names present in the database.

    Args:
        None
    Returns:
        List[str]: State names in alphabetical order.
    """

    return list_states()


@_make_tool
def get_state_level_customers_tool(year: int, state_name: str) -> int:
    """Return the number of regulated-business customers for a given *state* and
    *year*.

    Args:
        year (int): Fiscal year.
        state_name (str): Full state name (e.g., "New Jersey").
    Returns:
        int: Customer count for the specified state.
    """

    return get_state_level_customers(year, state_name)


@_make_tool
def get_segment_revenue_millions_tool(year: int, segment_name: str) -> float:
    """Return operating revenue (in millions of USD) for the specified segment
    and year.

    Args:
        year (int): Fiscal year.
        segment_name (str): Segment identifier.
    Returns:
        float: Revenue in millions.
    """

    return get_segment_revenue_millions(year, segment_name)


###############################################################################
#                              PUBLIC  EXPORTS
###############################################################################

TOOLS = [
    list_available_report_years_tool,
    list_company_segments_tool,
    get_total_customers_for_segment_tool,
    get_population_served_millions_for_segment_tool,
    list_states_tool,  # decoy but useful for deeper analysis
    get_state_level_customers_tool,  # decoy
    get_segment_revenue_millions_tool,  # decoy
]
