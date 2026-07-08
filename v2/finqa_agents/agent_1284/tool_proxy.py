"""tool_proxy.py
=================
A thin adapter layer so that **agent_runner.py** can import a list called
`TOOLS` containing *smolagents*-compatible wrappers around the domain helper
functions found in `tools_augmented.py`.

Each wrapper simply:
  • exposes a rich, human-readable docstring (so the LLM knows what it does),
  • delegates the actual work to the underlying implementation, and
  • is decorated with `@_make_tool` so that *smolagents* treats it as an
    invocable tool.
"""
from __future__ import annotations

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # type: ignore – provided in eval env

# ---------------------------------------------------------------------------
# Import the real business-logic helpers we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_beginning_nonvested_units,
    get_net_units_for_event_type,
    compute_year_end_without_grants,
    get_total_granted_units,
    list_all_event_types_for_year,
)

###############################################################################
# 🛠️  Wrapper functions – one per helper in tools_augmented.py __all__
###############################################################################


@_make_tool
def get_beginning_nonvested_units_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return the *non-vested* performance share units outstanding on **Jan 1**.

    Args:
        fiscal_year: Target fiscal year (e.g., `2011`).

    Returns:
        Number of non-vested performance share units outstanding **at the very
        start** of the given fiscal year.
    """

    return get_beginning_nonvested_units(fiscal_year)


@_make_tool
def get_net_units_for_event_type_tool(fiscal_year: int, event_type: str) -> int:  # noqa: D401
    """Return the *net* signed unit impact of a specific in-year event type.

    Args:
        fiscal_year: Fiscal year of interest (e.g., `2011`).
        event_type: Event category such as `"GRANT"`, `"VESTING"`, or
            `"CANCELLATION"` (case-insensitive).

    Returns:
        Signed integer representing the **sum** of all units linked to the
        requested event type within the fiscal year.
    """

    return get_net_units_for_event_type(fiscal_year, event_type)


@_make_tool
def compute_year_end_without_grants_tool(start_units: int, vesting_change: int) -> int:  # noqa: D401
    """Compute a hypothetical year-end balance *assuming no new grants*.

    Args:
        start_units: Units outstanding at the beginning of the year.
        vesting_change: Net units that vested / transferred out during the
            year (typically a **negative** number).

    Returns:
        Hypothetical non-vested balance as of year-end *if* no additional GRANT
        events occurred.
    """

    return compute_year_end_without_grants(start_units, vesting_change)


@_make_tool
def get_total_granted_units_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return total units *granted* during a fiscal year.

    Args:
        fiscal_year: Year to inspect.

    Returns:
        Total number of performance share units granted in that year (always a
        non-negative integer).
    """

    return get_total_granted_units(fiscal_year)


@_make_tool
def list_all_event_types_for_year_tool(fiscal_year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """List every event type alongside its net unit impact for a fiscal year.

    Args:
        fiscal_year: Fiscal year to query.

    Returns:
        List of `(event_type, net_units)` tuples covering all distinct event
        categories recorded for the specified year.
    """

    return list_all_event_types_for_year(fiscal_year)


###############################################################################
# Public list that agent_runner.py expects
###############################################################################

TOOLS = [
    get_beginning_nonvested_units_tool,
    get_net_units_for_event_type_tool,
    compute_year_end_without_grants_tool,
    get_total_granted_units_tool,
    list_all_event_types_for_year_tool,
]
