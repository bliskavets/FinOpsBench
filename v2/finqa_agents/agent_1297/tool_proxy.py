from __future__ import annotations

"""Proxy layer that exposes the low-level DB helpers in *tools_augmented.py*
via the @_make_tool decorator so that *smolagents* can discover and call them.

The public surface area must match exactly the tools referenced by the
system-prompt / agent-runner so we wrap each relevant function and then
collect them in the TOOLS list that *agent_runner.py* imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw implementations that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_region_id_by_keyword as _find_region_id_by_keyword,
    get_region_name as _get_region_name,
    get_audited_annual_spread as _get_audited_annual_spread,
    get_estimated_annual_spread as _get_estimated_annual_spread,
    get_quarterly_spreads as _get_quarterly_spreads,
    compute_average as _compute_average,
    compute_difference as _compute_difference,
    format_as_currency as _format_as_currency,
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool so that *smolagents*
# can generate the JSON schema automatically.
###############################################################################


@_make_tool
def find_region_id_by_keyword(keyword: str) -> int:  # noqa: D401
    """Return the *region_id* whose *name* contains **keyword** (case-insensitive).

    Args:
        keyword: Sub-string to look for in the region name (e.g. "chicago").

    Returns:
        Integer identifier of the first matching region.
    """

    return _find_region_id_by_keyword(keyword)


@_make_tool
def get_region_name(region_id: int) -> str:  # noqa: D401
    """Resolve **region_id** to its descriptive market name.

    Args:
        region_id: Internal numeric identifier returned by the DB.

    Returns:
        The human-readable name of the region/market.
    """

    return _get_region_name(region_id)


@_make_tool
def get_audited_annual_spread(region_id: int, year: int) -> float:  # noqa: D401
    """Fetch the *audited* annual crack-spread ($/bbl) for a region and year.

    Args:
        region_id: Internal numeric identifier of the region.
        year: Calendar/fiscal year (e.g. 2008).

    Returns:
        The audited annual spread expressed in dollars per barrel.
    """

    return _get_audited_annual_spread(region_id, year)


@_make_tool
def get_estimated_annual_spread(region_id: int, year: int) -> Optional[float]:  # noqa: D401
    """Fetch an *unaudited* or *estimated* annual crack-spread value if present.

    Args:
        region_id: Internal numeric identifier of the region.
        year: Target year.

    Returns:
        The estimated spread, or **None** when unavailable.
    """

    return _get_estimated_annual_spread(region_id, year)


@_make_tool
def get_quarterly_spreads(region_id: int, year: int) -> List[float]:  # noqa: D401
    """Return quarterly crack-spreads (Q1-Q4) for a given region and year.

    Args:
        region_id: Internal numeric identifier of the region.
        year: Calendar/fiscal year (e.g. 2008).

    Returns:
        List of four floats corresponding to quarters 1-4.
    """

    return _get_quarterly_spreads(region_id, year)


@_make_tool
def compute_average(values: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of **values**.

    Args:
        values: List of numeric values.

    Returns:
        The average of the supplied numbers.
    """

    return _compute_average(values)


@_make_tool
def compute_difference(a: float, b: float) -> float:  # noqa: D401
    """Return *a − b* (useful for comparing two spreads).

    Args:
        a: First numeric operand (minuend).
        b: Second numeric operand (subtrahend).

    Returns:
        The difference (a minus b).
    """

    return _compute_difference(a, b)


@_make_tool
def format_as_currency(value: float) -> str:  # noqa: D401
    """Format **value** as a string like "$ 0.82".

    Args:
        value: Numeric amount to format.

    Returns:
        Formatted currency string with a leading dollar sign and two decimals.
    """

    return _format_as_currency(value)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    find_region_id_by_keyword,
    get_region_name,
    get_audited_annual_spread,
    get_estimated_annual_spread,
    get_quarterly_spreads,
    compute_average,
    compute_difference,
    format_as_currency,
]
