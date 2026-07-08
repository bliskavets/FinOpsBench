from __future__ import annotations

"""tool_proxy.py

Expose the augmented catastrophe-loss helpers as *smolagents*-compatible tools.

Each plain-Python function imported from ``tools_augmented`` is wrapped with the
``@_make_tool`` decorator, which attaches a JSON schema derived from the
function’s type hints **and** its docstring.  *smolagents* is strict: **every**
parameter appearing in the type signature must also be documented in the
Docstring (Google / NumPy style accepted).  Failure to do so causes a
``DocstringParsingException`` at import time.

The list named ``TOOLS`` is what ``agent_runner.py`` imports to provide the LLM
agent with its callable toolbox.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (plain Python – not decorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_years_with_events,
    get_event_ids_for_year,
    get_event_financials,
    calculate_event_net_loss,
    sum_losses,
    get_yearly_net_loss_from_summary,
    compute_ratio,
    # Decoy helpers – not required for the optimal reasoning chain
    get_average_gross_loss,
    list_event_names_for_year,
)

###############################################################################
# 1. Wrap each helper with @_make_tool and **fully document** its parameters
###############################################################################


@_make_tool
def list_all_years_with_events_tool() -> List[int]:
    """Return every calendar year that has at least one recorded catastrophe event.

    Args:
        None
    Returns:
        A list containing the distinct calendar years (e.g. ``[2006, 2007, …]``).
    """

    return list_all_years_with_events()


@_make_tool
def get_event_ids_for_year_tool(year: int) -> List[int]:
    """List all catastrophe *event_id* values that occurred within a calendar year.

    Args:
        year: The calendar year of interest, for example ``2010``.

    Returns:
        An ordered list of integer ``event_id`` values corresponding to every
        catastrophe recorded in that year.
    """

    return get_event_ids_for_year(year)


@_make_tool
def get_event_financials_tool(event_id: int) -> Tuple[float, float, float]:
    """Retrieve the financial figures for a single catastrophe event.

    Args:
        event_id: Identifier obtained via ``get_event_ids_for_year``.

    Returns:
        A tuple ``(gross_loss, recovery_amount, cession_amount)`` – each element
        expressed in *millions of USD*.
    """

    return get_event_financials(event_id)


@_make_tool
def calculate_event_net_loss_tool(gross: float, recovery: float, cession: float) -> float:
    """Compute the *net* loss for a catastrophe event.

    Args:
        gross: Gross loss before any reinsurance (millions USD).
        recovery: Amount recovered through event-specific reinsurance (millions USD).
        cession: Amount ceded under corporate-level programmes (millions USD).

    Returns:
        Net loss for the event, rounded to one decimal place (millions USD).
    """

    return calculate_event_net_loss(gross, recovery, cession)


@_make_tool
def sum_losses_tool(losses: List[float]) -> float:
    """Aggregate multiple loss amounts into a single total.

    Args:
        losses: A list of numeric loss figures (each in millions USD).

    Returns:
        The total of ``losses`` rounded to one decimal place (millions USD).
    """

    return sum_losses(losses)


@_make_tool
def get_yearly_net_loss_from_summary_tool(year: int) -> float:
    """Fetch the cached yearly net catastrophe loss from the summary table.

    Args:
        year: Calendar year whose net loss is requested (e.g. ``2009``).

    Returns:
        Net pre-tax catastrophe loss for the specified year (millions USD).
    """

    return get_yearly_net_loss_from_summary(year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Return the ratio ``numerator / denominator`` rounded to two decimals.

    Args:
        numerator: The dividend.
        denominator: The divisor – must be non-zero.

    Returns:
        A float representing the ratio rounded to two decimal places.
    """

    return compute_ratio(numerator, denominator)

###############################################################################
# 2. Decoy / supplementary tools – included for completeness
###############################################################################


@_make_tool
def get_average_gross_loss_tool(year: int) -> float:
    """Compute the average *gross* loss per event for the given year (informational).

    Args:
        year: Calendar year.

    Returns:
        Average gross loss across all events in that year (millions USD).
    """

    return get_average_gross_loss(year)


@_make_tool
def list_event_names_for_year_tool(year: int) -> List[str]:
    """Return the human-readable names of catastrophe events in a year.

    Args:
        year: Calendar year.

    Returns:
        A list of event name strings.
    """

    return list_event_names_for_year(year)

###############################################################################
# 3. Public list of tool objects expected by `agent_runner.py`
###############################################################################

TOOLS = [
    list_all_years_with_events_tool,
    get_event_ids_for_year_tool,
    get_event_financials_tool,
    calculate_event_net_loss_tool,
    sum_losses_tool,
    get_yearly_net_loss_from_summary_tool,
    compute_ratio_tool,
    # Decoy tools
    get_average_gross_loss_tool,
    list_event_names_for_year_tool,
]
