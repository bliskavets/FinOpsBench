from __future__ import annotations

"""tool_proxy.py

This file exposes a *TOOLS* list compatible with the usage pattern in
`agent_runner.py`.  Every underlying helper in `tools_augmented.py` is
wrapped with the `@_make_tool` decorator from *smolagents*, which turns a
plain Python callable (with a full doc-string) into a `Tool` object that an
LLM agent can invoke via the OpenAI function-calling interface.

Only these wrapper functions – suffixed with `_tool` – are exported; the raw
helpers stay in `tools_augmented.py`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_events_by_date,
    get_instrument_for_event,
    get_rate_for_event,
    compute_difference,
    format_percentage,
    list_all_instruments,
    get_stated_rate_for_event,
)

###############################################################################
# Core tools
###############################################################################

@_make_tool
def list_events_by_date_tool(month: str, year: int) -> List[int]:  # noqa: D401
    """Return the IDs of **all** events that occurred in a given month/year.

    Args:
        month: Calendar month name (case-insensitive), e.g. "august".
        year:  Four-digit calendar year, e.g. ``2012``.

    Returns:
        A list of integer event IDs.  The list is empty if no events match.
    """
    return list_events_by_date(month, year)


@_make_tool
def get_instrument_for_event_tool(event_id: int) -> str:  # noqa: D401
    """Resolve an *event_id* to its corresponding instrument name.

    Args:
        event_id: Primary-key from the *events* table.

    Returns:
        Human-readable instrument label, e.g. "fixed rate notes due 2025".
    """
    return get_instrument_for_event(event_id)


@_make_tool
def get_rate_for_event_tool(event_id: int, rate_type: str = "effective") -> float:  # noqa: D401
    """Fetch the first rate of *rate_type* for the specified *event_id*.

    Args:
        event_id: Identifier previously obtained via *list_events_by_date*.
        rate_type: Category of rate – typically "effective" or "stated".
            Defaults to "effective".

    Returns:
        Numeric interest-rate value (percentage points), e.g. ``3.11``.
    """
    return get_rate_for_event(event_id, rate_type)


@_make_tool
def compute_difference_tool(old_rate: float, new_rate: float) -> float:  # noqa: D401
    """Return *new_rate − old_rate* expressed in percentage points.

    Args:
        old_rate: Historic/base interest rate.
        new_rate: Recent/comparison interest rate.

    Returns:
        Difference in percentage-point terms.  Can be negative.
    """
    return compute_difference(old_rate, new_rate)


@_make_tool
def format_percentage_tool(value: float) -> str:  # noqa: D401
    """Pretty-format *value* with sign, two decimals and a trailing "%".

    Args:
        value: Numeric difference in percentage points.

    Returns:
        A string like "-0.21%" or "+0.45%".
    """
    return format_percentage(value)

###############################################################################
# Supplementary / distraction tools – not required for the optimal plan
###############################################################################

@_make_tool
def list_all_instruments_tool() -> List[str]:  # noqa: D401
    """Return the names of **all** debt instruments in the database.

    Primarily provided to enlarge the agent's action space; unnecessary for
    the canonical solution.

    Returns:
        A list of instrument names.
    """
    return list_all_instruments()


@_make_tool
def get_stated_rate_for_event_tool(event_id: int) -> Optional[float]:  # noqa: D401
    """Return the *stated* (coupon) rate for *event_id*, if available.

    Args:
        event_id: Event identifier.

    Returns:
        The stated coupon rate as ``float`` or ``None`` if the event lacks one.
    """
    return get_stated_rate_for_event(event_id)

###############################################################################
# TOOLS list – imported by `agent_runner.py`
###############################################################################

TOOLS = [
    list_events_by_date_tool,
    get_instrument_for_event_tool,
    get_rate_for_event_tool,
    compute_difference_tool,
    format_percentage_tool,
    # Extra / decoy tools
    list_all_instruments_tool,
    get_stated_rate_for_event_tool,
]
