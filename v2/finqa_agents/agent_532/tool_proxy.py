from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
Expose the high-level helper functions in ``tools_augmented.py`` as
*smolagents*-compatible tools.  Each helper is wrapped with the
``@_make_tool`` decorator so that *smolagents* can build the JSON schema that
OpenAI function-calling requires.
-------------------------------------------------------------------------------"""

from typing import List, TypedDict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (pure business logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_quarters_for_year,
    get_quarter_date_range,
    get_total_shares_repurchased,
    list_employee_attested_events,
    sum_attested_shares,
    get_employee_names,
    get_average_price_by_month,
)

###############################################################################
# Auxiliary type used to give *precise* parameter schemas
###############################################################################

class AttestedEvent(TypedDict):
    """Shape of a single attested-share event returned by the DB helper."""

    employee_name: str
    shares_attested: int
    reason: str

###############################################################################
# Core tools – these are required for the optimal reasoning trajectory
###############################################################################


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[str]:
    """Return the quarter labels belonging to *year* (e.g. ["Q1 2007", …]).

    Args:
        year: Four-digit calendar year (e.g. ``2007``).

    Returns:
        A list of quarter labels ordered by quarter number.
    """

    return list_quarters_for_year(year)


@_make_tool
def get_quarter_date_range_tool(quarter_label: str) -> tuple[str, str]:
    """Return the inclusive start / end dates spanned by *quarter_label*.

    Args:
        quarter_label: Symbolic quarter identifier such as ``"Q4 2007"``.

    Returns:
        ``(start_date, end_date)`` – both ISO‐8601 date strings.
    """

    return get_quarter_date_range(quarter_label)


@_make_tool
def get_total_shares_repurchased_tool(start_date: str, end_date: str) -> int:
    """Aggregate ``shares_purchased`` between *start_date* and *end_date*.

    Args:
        start_date: Inclusive period start in ``YYYY-MM-DD`` format.
        end_date:   Inclusive period end   in ``YYYY-MM-DD`` format.

    Returns:
        Total shares repurchased in the specified window.
    """

    return get_total_shares_repurchased(start_date, end_date)


@_make_tool
def list_employee_attested_events_tool(quarter_label: str) -> List[AttestedEvent]:
    """Return detailed attested-share events for *quarter_label*.

    Args:
        quarter_label: Quarter identifier, e.g. ``"Q4 2007"``.

    Returns:
        A list where each item contains ``employee_name``, ``shares_attested``
        and ``reason``.
    """

    # The underlying helper already returns objects that comply with the
    # ``AttestedEvent`` schema.
    return list_employee_attested_events(quarter_label)  # type: ignore[return-value]


@_make_tool
def sum_attested_shares_tool(events: List[AttestedEvent]) -> int:
    """Sum the ``shares_attested`` field across *events*.

    Args:
        events: Output of ``list_employee_attested_events_tool``.

    Returns:
        Integer total of attested shares.
    """

    # Delegate to the domain helper.
    return sum_attested_shares(events)  # type: ignore[arg-type]

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution
###############################################################################


@_make_tool
def get_employee_names_tool() -> List[str]:
    """Return the names of all employees (noise helper)."""

    return get_employee_names()


@_make_tool
def get_average_price_by_month_tool(year: int, month: int) -> float:
    """Return the average price paid for share repurchases in *month*/*year*.

    Args:
        year:  Calendar year (e.g. 2007).
        month: Month number 1–12.
    """

    return get_average_price_by_month(year, month)

###############################################################################
# Public aggregation – this is what ``agent_runner.py`` imports
###############################################################################

TOOLS = [
    list_quarters_for_year_tool,
    get_quarter_date_range_tool,
    get_total_shares_repurchased_tool,
    list_employee_attested_events_tool,
    sum_attested_shares_tool,
    get_employee_names_tool,
    get_average_price_by_month_tool,
]
