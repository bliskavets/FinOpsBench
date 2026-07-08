from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin shim that exposes the *domain* implementation functions contained in
`tools_augmented.py` as smolagents-compatible **tools**.  Each public wrapper
is annotated with @_make_tool so that smolagents can generate the correct JSON
schemas for function-calling LLMs.

Only *wrapping* is done here – all heavy lifting remains in tools_augmented.py.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_annual_shipment_units_million,
    convert_million_to_billion,
    get_yoy_percent_change,
    get_baseline_total_volume,
    compute_excess_above_baseline,
    apply_percent_change_to_excess,
    # distraction helpers – still exported so the agent sees a richer palette
    list_all_products_by_segment,
    get_quarterly_shipment_sum_million,
)

###############################################################################
# Core analytical tools (required for the optimal reasoning path)
###############################################################################


@_make_tool
def get_annual_shipment_units_million_tool(product_name: str, year: int) -> float:  # noqa: D401,E501
    """Return the *annual* shipment volume for a tobacco product.

    Args:
        product_name: Human-readable product name (e.g. "cigarettes").
        year: Calendar/fiscal year (e.g. ``2016``).

    Returns:
        Shipment volume expressed in **million units**.
    """

    return get_annual_shipment_units_million(product_name, year)


@_make_tool
def convert_million_to_billion_tool(units_million: float) -> float:  # noqa: D401
    """Convert a volume from *millions* of units to *billions* of units.

    Args:
        units_million: Volume in million units.

    Returns:
        Identical volume expressed in billion units.
    """

    return convert_million_to_billion(units_million)


@_make_tool
def get_yoy_percent_change_tool(product_name: str, year: int) -> float:  # noqa: D401,E501
    """Fetch the signed year-over-year percentage change stored in the DB.

    Args:
        product_name: Product name (e.g. "cigarettes").
        year: Year whose YoY change should be retrieved (e.g. 2016).

    Returns:
        The YoY change (negative ⇒ decline, positive ⇒ growth).
    """

    return get_yoy_percent_change(product_name, year)


@_make_tool
def get_baseline_total_volume_tool() -> float:  # noqa: D401
    """Return the fixed baseline that corresponds to 100-billion units.

    Returns:
        The constant *100.0* (billions).
    """

    return get_baseline_total_volume()


@_make_tool
def compute_excess_above_baseline_tool(volume_billion: float, baseline_billion: float) -> float:  # noqa: E501,D401
    """Compute how much a volume exceeds a given baseline.

    Args:
        volume_billion: Observed shipment volume (billions of units).
        baseline_billion: Baseline level (billions) – usually 100.

    Returns:
        ``volume_billion - baseline_billion``
    """

    return compute_excess_above_baseline(volume_billion, baseline_billion)


@_make_tool
def apply_percent_change_to_excess_tool(excess: float, percent_change: float, reference_volume: float) -> float:  # noqa: E501,D401
    """Apply a percentage change again to an excess volume.

    The domain-specific formula is
        ``result = excess - (percent_change / 100) * reference_volume``.

    Args:
        excess: Excess volume (billions).
        percent_change: Absolute percent value, e.g. ``2.5``.
        reference_volume: Reference against which the change was measured.

    Returns:
        New excess volume after applying the change.
    """

    return apply_percent_change_to_excess(excess, percent_change, reference_volume)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal chain
###############################################################################


@_make_tool
def list_all_products_by_segment_tool(segment: str) -> List[str]:  # noqa: D401
    """List product names that belong to a reporting segment (e.g. Smokeable).

    Provided mainly as additional context; unnecessary for the main answer.

    Args:
        segment: Segment name such as "Smokeable" or "Wine".

    Returns:
        A list of product names in that segment.
    """

    return list_all_products_by_segment(segment)


@_make_tool
def get_quarterly_shipment_sum_million_tool(product_name: str, year: int) -> float:  # noqa: D401,E501
    """Return the *sum* of quarterly shipments for a product and year.

    Args:
        product_name: Product name (e.g. "cigarettes").
        year: Calendar year whose quarters are to be summed.

    Returns:
        Shipment volume in **million units** aggregated over quarters.
    """

    return get_quarterly_shipment_sum_million(product_name, year)

###############################################################################
# Export list expected by agent_runner.py
###############################################################################

TOOLS = [
    # core tools
    get_annual_shipment_units_million_tool,
    convert_million_to_billion_tool,
    get_yoy_percent_change_tool,
    get_baseline_total_volume_tool,
    compute_excess_above_baseline_tool,
    apply_percent_change_to_excess_tool,
    # extras
    list_all_products_by_segment_tool,
    get_quarterly_shipment_sum_million_tool,
]
