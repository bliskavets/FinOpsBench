from __future__ import annotations

"""tool_proxy.py – Bridges the *tools_augmented* domain layer with the
HuggingFace *smolagents* runtime used in *agent_runner.py*.

For every low-level helper in *tools_augmented.py* we expose a thin wrapper
function decorated by ``@_make_tool``.  These wrappers are collected in the
``TOOLS`` list that *agent_runner.py* imports and feeds into
``ToolCallingAgent``.
"""

from typing import List, Dict, Any, Optional

from tools_augmented import (
    list_regions,
    get_region_id,
    list_periods,
    get_period_id,
    get_projection,
    get_fx_rate,
    convert_to_usd,
    calculate_average_annual,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# 1. Region helpers                                                           #
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return every region name stored in the pension-projection database.

    Returns:
        A list of region names (e.g. ``["International", "US", ...]``).
    """

    return list_regions()


@_make_tool
def get_region_id_tool(region_name: str) -> Optional[int]:
    """Resolve a human-readable *region_name* to its internal identifier.

    Args:
        region_name: Region name such as "International" (case-insensitive).

    Returns:
        The integer *id* of the region, or **None** if the region does not
        exist in the database.
    """

    return get_region_id(region_name)

###############################################################################
# 2. Period helpers                                                           #
###############################################################################


@_make_tool
def list_periods_tool() -> List[Dict[str, int]]:
    """Return every period span present in the database.

    Each dictionary in the returned list has keys:
        * ``start_year`` – first year in the span (inclusive)
        * ``end_year``   – last  year in the span (inclusive)
    """

    return list_periods()


@_make_tool
def get_period_id_tool(start_year: int, end_year: int) -> Optional[int]:
    """Return the internal identifier for the supplied *start_year*–*end_year* span.

    Args:
        start_year: First year of the span (inclusive).
        end_year:   Last year of the span (inclusive).

    Returns:
        The integer *id* for that period, or **None** if the span is not found.
    """

    return get_period_id(start_year, end_year)

###############################################################################
# 3. Projection retrieval                                                     #
###############################################################################


@_make_tool
def get_projection_tool(region_id: int, period_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve the projected benefit payment for the given *region_id* & *period_id*.

    Args:
        region_id: Numeric identifier of the region (see ``get_region_id_tool``).
        period_id: Numeric identifier of the period (see ``get_period_id_tool``).

    Returns:
        ``{"amount": float, "currency": str}`` or **None** when no record exists.
    """

    return get_projection(region_id, period_id)

###############################################################################
# 4. FX helpers                                                               #
###############################################################################


@_make_tool
def get_fx_rate_tool(year: int, from_currency: str, to_currency: str) -> Optional[float]:
    """Return the FX rate for *from_currency* → *to_currency* in the specified *year*.

    Args:
        year:          Calendar year of the desired FX rate (e.g., 2025).
        from_currency: ISO code of the source currency (e.g., "EUR").
        to_currency:   ISO code of the target currency (e.g., "USD").

    Returns:
        The FX rate as a float, or **None** if no rate is stored.
    """

    return get_fx_rate(year, from_currency, to_currency)


@_make_tool
def convert_to_usd_tool(amount: float, year: int, currency: str) -> float:
    """Convert *amount* from *currency* into USD using the FX rate for *year*.

    Args:
        amount:   Monetary amount expressed in *currency* (millions).
        year:     Year that determines which FX rate to use.
        currency: ISO currency code of the *amount* (e.g., "EUR").

    Returns:
        The converted amount in USD (millions).
    """

    return convert_to_usd(amount, year, currency)

###############################################################################
# 5. Arithmetic helper                                                        #
###############################################################################


@_make_tool
def calculate_average_annual_tool(amount: float, start_year: int, end_year: int) -> float:
    """Divide a multi-year *amount* evenly across its inclusive span.

    Args:
        amount:     Total amount covering the entire span (millions).
        start_year: First year in the span (inclusive).
        end_year:   Last  year in the span (inclusive).

    Returns:
        Average *per-year* amount rounded to two decimals.
    """

    return calculate_average_annual(amount, start_year, end_year)

###############################################################################
# 6. Aggregate list of exposed tools                                          #
###############################################################################

TOOLS = [
    list_regions_tool,
    get_region_id_tool,
    list_periods_tool,
    get_period_id_tool,
    get_projection_tool,
    get_fx_rate_tool,
    convert_to_usd_tool,
    calculate_average_annual_tool,
]
