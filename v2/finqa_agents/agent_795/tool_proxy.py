from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the augmented-finance helper functions to *smolagents* by
wrapping them with the `@tool` decorator.  The resulting ``TOOLS``
list is imported by *agent_runner.py*.
"""

from typing import List, Dict, Any, Optional

# Domain-specific helpers -----------------------------------------------------
from tools_augmented import (
    get_year_end_outstanding_shares,
    compute_difference,
    calculate_percentage,
    truncate_to_integer,
    list_quarterly_balances,
    get_share_events,
)

# smolagents wrapper ----------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – actually required to solve the task
###############################################################################


@_make_tool
def get_year_end_outstanding_shares_tool(year: int) -> int:  # noqa: D401
    """Return the official number of shares outstanding on 31-Dec of *year*.

    Args:
        year: Calendar year for which the 31-December balance is requested.

    Returns:
        Integer representing shares outstanding.
    """
    return get_year_end_outstanding_shares(year)


@_make_tool
def compute_difference_tool(start_value: int, end_value: int) -> int:  # noqa: D401
    """Return **end_value − start_value**.

    Args:
        start_value: The beginning value (minuend).
        end_value:   The ending value (subtrahend).

    Returns:
        Arithmetic difference between *end_value* and *start_value*.
    """
    return compute_difference(start_value, end_value)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:  # noqa: D401
    """Calculate a percentage as ``100 × part / whole``.

    Args:
        part:  Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation (must not be zero).

    Returns:
        Floating-point percentage value.
    """
    return calculate_percentage(part, whole)


@_make_tool
def truncate_to_integer_tool(value: float) -> int:  # noqa: D401
    """Drop the fractional component of *value* (equivalent to ⌊value⌋).

    Args:
        value: A floating-point number.

    Returns:
        Integer portion of *value*.
    """
    return truncate_to_integer(value)

###############################################################################
# Distraction / supplementary tools – not needed for the optimal solution
###############################################################################


@_make_tool
def list_quarterly_balances_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return *noisy* quarterly share balances for *year* (decoy data).

    Args:
        year: Calendar year (e.g. 2012).

    Returns:
        List of dictionaries, each with keys ``quarter`` and ``shares_outstanding``.
    """
    return list_quarterly_balances(year)


@_make_tool
def get_share_events_tool(year: int, event_type: Optional[str] = None) -> List[Dict[str, Any]]:  # noqa: D401
    """Return synthetic share-event records (issue, buyback, cancellation, …).

    Args:
        year:       Calendar year to filter on.
        event_type: Optional event-type filter (e.g., "issue").

    Returns:
        A list of event dictionaries.
    """
    return get_share_events(year, event_type)

###############################################################################
# Public constant consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_year_end_outstanding_shares_tool,
    compute_difference_tool,
    calculate_percentage_tool,
    truncate_to_integer_tool,
    # Decoys ----------------------------------------------------
    list_quarterly_balances_tool,
    get_share_events_tool,
]
