from __future__ import annotations

"""tool_proxy.py
This module exposes the toolbox that the *smolagents* `ToolCallingAgent` will
consume.  Each wrapper function is decorated with `@_make_tool`, turning it
into a `Tool` object that the agent can call.  The wrappers simply delegate
to the domain-logic functions implemented in *tools_augmented.py*.

A list named `TOOLS` is exported at the bottom and imported by `agent_runner.py`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers implemented elsewhere
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_schedules,
    find_schedules_by_keyword,
    list_year_labels,
    get_amount_for_year,
    get_schedule_currency,
    compute_percentage,
)

###############################################################################
#                             TOOL WRAPPERS                                   #
###############################################################################


@_make_tool
def list_all_schedules_tool() -> List[Tuple[int, str]]:
    """Return the IDs and descriptions for *all* schedules present in the DB.

    Returns:
        A list of tuples ``[(schedule_id, description), ...]`` ordered by
        ``schedule_id``.
    """

    return list_all_schedules()


@_make_tool
def find_schedules_by_keyword_tool(keyword: str) -> List[int]:
    """Locate schedules whose description contains *keyword* (case-insensitive).

    Args:
        keyword: The search term to match against schedule descriptions.  For
            example, passing ``"operating lease"`` returns all schedule IDs
            whose description includes that phrase.

    Returns:
        A list of integer schedule IDs (possibly empty if no matches).
    """

    return find_schedules_by_keyword(keyword)


@_make_tool
def list_year_labels_tool(schedule_id: int) -> List[str]:
    """List the year labels available for a given schedule.

    Args:
        schedule_id: The ID of the schedule whose year labels are requested.

    Returns:
        A list like ``["2007", "2008", "total"]``.
    """

    return list_year_labels(schedule_id)


@_make_tool
def get_amount_for_year_tool(schedule_id: int, year_label: str) -> int:
    """Fetch the amount (in thousands of USD) for a particular year label.

    Args:
        schedule_id: Identifier of the schedule that contains the desired row.
        year_label: Year label such as ``"2007"``, ``"thereafter"`` or
            ``"total"``.

    Returns:
        The corresponding amount expressed in *thousands* of U.S. dollars.
    """

    return get_amount_for_year(schedule_id, year_label)


@_make_tool
def get_schedule_currency_tool(schedule_id: int) -> str:
    """Return the ISO currency code for *schedule_id*.

    Args:
        schedule_id: The ID of the schedule whose currency you wish to know.

    Returns:
        Three-letter currency code such as ``"USD"``.
    """

    return get_schedule_currency(schedule_id)


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """Convert two integers into a formatted percentage string.

    Args:
        numerator: The numerator in the percentage calculation.
        denominator: The denominator in the percentage calculation (must be
            non-zero).
        decimal_places: Desired number of decimal places (default: ``1``).

    Returns:
        A string such as ``"15.3%"`` representing
        ``numerator / denominator * 100`` rounded half-up.
    """

    return compute_percentage(numerator, denominator, decimal_places)


###############################################################################
#                         EXPORT LIST FOR agent_runner                        #
###############################################################################

TOOLS = [
    list_all_schedules_tool,
    find_schedules_by_keyword_tool,
    list_year_labels_tool,
    get_amount_for_year_tool,
    get_schedule_currency_tool,
    compute_percentage_tool,
]
