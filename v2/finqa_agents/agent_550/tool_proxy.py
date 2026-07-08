from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools.
The only purpose of this file is to wrap every primitive function with the
``@_make_tool`` decorator **and** to provide docstrings that include explicit
argument / return-value descriptions so that *smolagents* can auto-generate the
JSON schemas it needs for function-calling.

Nothing here implements new business-logic.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level helpers that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_years,
    get_year_end_case_count,
    calculate_net_change,
    summarise_year_movements,
    list_lawsuit_statuses,
    get_lawsuit_count_by_status,
)

###############################################################################
# 🛠️  Wrap each primitive helper with @_make_tool so the agent can call it
###############################################################################


@_make_tool
def list_reporting_years_tool() -> List[int]:
    """Return a sorted list of calendar years for which asbestos-case data exist.

    Args:
        None
    Returns:
        List[int]: An ascending list of years present in the database 
        (e.g., ``[2008, 2009, 2010, 2011]``).
    """

    return list_reporting_years()


@_make_tool
def get_year_end_case_count_tool(year: int) -> int:
    """Return the number of outstanding asbestos cases as of **31-Dec** *year*.

    Args:
        year: Calendar year to query (e.g., ``2010``).

    Returns:
        int: Case count recorded on 31-Dec-<year>.
    """

    return get_year_end_case_count(year)


@_make_tool
def calculate_net_change_tool(begin: int, end: int) -> int:
    """Compute the net change between two balances.

    Args:
        begin: Beginning balance (integer).
        end:   Ending balance (integer).

    Returns:
        int: ``end − begin``.  A negative value indicates a net decrease.
    """

    return calculate_net_change(begin, end)


@_make_tool
def summarise_year_movements_tool(year: int) -> Dict[str, int]:
    """Return signed activity-line quantities for the specified *year*.

    Args:
        year: Calendar year whose movements should be summarised.

    Returns:
        Dict[str, int]: Mapping from movement label (e.g., "New cases filed")
        to its signed quantity.
    """

    return summarise_year_movements(year)


# ---------------------------------------------------------------------------
# Distraction / noise tools – available but not needed for the optimal answer
# ---------------------------------------------------------------------------


@_make_tool
def list_lawsuit_statuses_tool() -> List[str]:
    """List distinct lawsuit-status values appearing in the general registry.

    Args:
        None
    Returns:
        List[str]: Sorted list of status strings (e.g., ``["closed", "pending"]``).
    """

    return list_lawsuit_statuses()


@_make_tool
def get_lawsuit_count_by_status_tool(status: str) -> int:
    """Count lawsuits whose *status* matches the supplied value.

    Args:
        status: Status to match (case-insensitive), e.g., ``"closed"``.

    Returns:
        int: Number of lawsuits whose ``status`` equals *status*.
    """

    return get_lawsuit_count_by_status(status)


# ---------------------------------------------------------------------------
# Aggregate all tool objects – this list is what ``agent_runner.py`` imports.
# ---------------------------------------------------------------------------

TOOLS = [
    list_reporting_years_tool,
    get_year_end_case_count_tool,
    calculate_net_change_tool,
    summarise_year_movements_tool,
    list_lawsuit_statuses_tool,
    get_lawsuit_count_by_status_tool,
]
