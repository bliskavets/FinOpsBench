from __future__ import annotations

"""tool_proxy.py – exposes *tools_augmented.py* functions to **smol-agents**.

This proxy module wraps every public helper from *tools_augmented.py* with the
`@smolagents.tools.tool` decorator so that `agent_runner.py` can import a list
named ``TOOLS`` and pass it directly to the ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_year_id,
    get_maturity_amount_for_yearsegment,
    get_segments_for_year,
    list_all_year_labels,
    list_loan_facilities,
    get_total_capacity,
    get_interest_rate,
)

###############################################################################
# Core tools (required for the correct answer)
###############################################################################


@_make_tool
def find_year_id_tool(year_label: str) -> Optional[int]:
    """Return the internal numeric identifier for the provided *year_label*.

    Args:
        year_label: Human-readable label such as ``"2019"`` or
            ``"2024 and thereafter"``.

    Returns:
        The integer ID used by the database, or ``None`` if the label does not
        exist.
    """
    return find_year_id(year_label)


@_make_tool
def get_maturity_amount_for_yearsegment_tool(
    year_id: int,
    *,
    segment: str = "scheduled",
) -> Optional[int]:
    """Fetch the maturity amount (in thousands) for *year_id* and *segment*.

    Args:
        year_id: Numeric identifier obtained from :pyfunc:`find_year_id_tool`.
        segment: Maturity-schedule segment name (defaults to ``"scheduled"``).

    Returns:
        The amount in thousands of USD (``int``) or ``None`` if not found.
    """
    return get_maturity_amount_for_yearsegment(year_id, segment)


@_make_tool
def get_segments_for_year_tool(year_id: int) -> List[str]:
    """List every maturity-schedule segment recorded for the given *year_id*.

    Args:
        year_id: The internal numeric identifier corresponding to a year label.

    Returns:
        A list of segment names, e.g. ``["scheduled", "projected", "stress_test"]``.
    """
    return get_segments_for_year(year_id)


@_make_tool
def list_all_year_labels_tool() -> List[str]:
    """Return all year labels stored in the debt-years dimension table.

    Returns:
        A list of strings representing the year labels.
    """
    return list_all_year_labels()

###############################################################################
# Auxiliary / distraction tools (not required for the optimal plan)
###############################################################################


@_make_tool
def list_loan_facilities_tool() -> List[str]:
    """Return the names of all loan facilities recorded in the database.

    Returns:
        A list of facility names.
    """
    return list_loan_facilities()


@_make_tool
def get_total_capacity_tool(facility_name: str) -> Optional[int]:
    """Return the total borrowing capacity for *facility_name*.

    Args:
        facility_name: Exact name of the facility (e.g. ``"Term A Loan"``).

    Returns:
        Capacity in thousands of USD, or ``None`` if the facility is unknown.
    """
    return get_total_capacity(facility_name)


@_make_tool
def get_interest_rate_tool(facility_name: str, as_of_date: str) -> Optional[float]:
    """Return the interest rate for *facility_name* on *as_of_date*.

    Args:
        facility_name: Name of the loan facility.
        as_of_date: Date string in the format ``YYYY-MM-DD``.

    Returns:
        The interest rate as a percentage, or ``None`` if unavailable.
    """
    return get_interest_rate(facility_name, as_of_date)

###############################################################################
# Aggregate list consumed by agent_runner.py
###############################################################################

TOOLS = [
    find_year_id_tool,
    get_maturity_amount_for_yearsegment_tool,
    get_segments_for_year_tool,
    list_all_year_labels_tool,
    list_loan_facilities_tool,
    get_total_capacity_tool,
    get_interest_rate_tool,
]