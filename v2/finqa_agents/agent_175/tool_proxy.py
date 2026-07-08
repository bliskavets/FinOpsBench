from __future__ import annotations

"""tool_proxy.py
Expose the domain-specific helpers from *tools_augmented.py* as SmolAgents
compatible tools.  Each helper is wrapped with the `@tool` decorator so that
an LLM can discover and invoke it during reasoning.
"""

from typing import List

from tools_augmented import (
    calculate_percentage,
    find_segment_id,
    get_fx_rate,
    get_revenue_for_segment_id,
    get_regional_revenue,
    list_all_segment_codes,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools required to answer the target question
###############################################################################


@_make_tool
def find_segment_id_tool(segment_code: str) -> int:  # noqa: D401
    """Return the *numeric* segment identifier for ``segment_code``.

    Args:
        segment_code: Short, case-insensitive identifier of the business
            segment (e.g. ``"gfs"``).

    Returns:
        Internal numeric id if the segment exists, otherwise **-1**.
    """

    return find_segment_id(segment_code)


@_make_tool
def get_revenue_for_segment_id_tool(segment_id: int, year: int) -> float:  # noqa: D401
    """Return the revenue (in millions USD) for *segment_id* in *year*.

    Args:
        segment_id: Numeric id obtained via :pyfunc:`find_segment_id_tool`.
        year: Fiscal year (e.g. ``2016``).

    Returns:
        Revenue amount in millions, or ``0.0`` if the record does not exist.
    """

    return get_revenue_for_segment_id(segment_id, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, rounding: int = 0) -> str:  # noqa: D401
    """Express *part* as a percentage of *whole* and format it.

    Args:
        part: Numerator value.
        whole: Denominator value.
        rounding: Number of decimal places to retain (default **0** for nearest
            integer).

    Returns:
        Percentage string such as ``"46%"``.
    """

    return calculate_percentage(part, whole, rounding)

###############################################################################
# Supplementary / distraction tools – not strictly required for the answer
###############################################################################


@_make_tool
def list_all_segment_codes_tool() -> List[str]:  # noqa: D401
    """Return every segment code present in the synthetic finance database.

    Returns:
        Alphabetically-sorted list of segment codes.
    """

    return list_all_segment_codes()


@_make_tool
def get_fx_rate_tool(year: int, currency: str) -> float:  # noqa: D401
    """Return the historical FX rate (currency ➜ USD) for *year*.

    Args:
        year: Calendar year.
        currency: ISO 4217 currency code (e.g. ``"EUR"``).

    Returns:
        Exchange rate as a float, or ``0.0`` if no data is available.
    """

    return get_fx_rate(year, currency)


@_make_tool
def get_regional_revenue_tool(segment_code: str, region: str, year: int) -> float:  # noqa: D401
    """Return regional revenue for *segment_code* in *region* and *year*.

    This is a decoy helper – not needed for the primary question but made
    available for completeness.

    Args:
        segment_code: Business segment code (e.g. ``"gfs"``).
        region: Geographic region code such as ``"EMEA"``.
        year: Fiscal year.

    Returns:
        Revenue amount in millions or ``0.0`` if not found.
    """

    return get_regional_revenue(segment_code, region, year)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    find_segment_id_tool,
    get_revenue_for_segment_id_tool,
    calculate_percentage_tool,
    list_all_segment_codes_tool,
    get_fx_rate_tool,
    get_regional_revenue_tool,
]
