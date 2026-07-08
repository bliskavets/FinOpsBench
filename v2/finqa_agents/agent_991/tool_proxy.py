from __future__ import annotations

"""tool_proxy.py – exposes the high-level finance helpers as *smolagents* tools.

The `agent_runner.py` script imports the `TOOLS` list from this file and feeds
those tool objects to a `ToolCallingAgent`.  We therefore (re-)wrap the core
functions in `tools_augmented.py` with the `@tool` decorator shipped with the
*smolagents* package and collect them into `TOOLS`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# Domain-specific helpers ----------------------------------------------------
from tools_augmented import (
    get_performance_target_value,
    aggregate_operating_cash_flow,
    convert_unit,
    compute_percentage,
    list_business_segments,
    get_segment_cash_flow,
    get_eps_target,  # deliberately a possible distractor
)

# ---------------------------------------------------------------------------
# Each exported wrapper *must* include parameter documentation so that
# smolagents can auto-generate correct JSON-schemas for the functions.
# ---------------------------------------------------------------------------


@_make_tool
def get_performance_target_value_tool(year: int, metric_name: str) -> Tuple[float, str]:
    """Return Entergy's *target* value for the given KPI and fiscal year.

    Args:
        year: Fiscal year of interest (e.g. ``2011``).
        metric_name: Descriptive name of the KPI (e.g. ``"Operating Cash Flow"``).

    Returns:
        A tuple ``(value, unit)`` where ``value`` is the numeric target and
        ``unit`` is its associated unit of measure ("billion", "million", etc.).
    """

    return get_performance_target_value(year, metric_name)


@_make_tool
def aggregate_operating_cash_flow_tool(year: int, output_unit: str = "billion") -> float:
    """Aggregate operating cash flow across *all* business segments.

    Args:
        year: Fiscal year to query.
        output_unit: Desired unit for the returned amount – accepted values are
            "million" or "billion" (default: "billion").

    Returns:
        Total operating cash flow for ``year`` expressed in ``output_unit``.
    """

    return aggregate_operating_cash_flow(year, output_unit)


@_make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary *amount* between supported units.

    Args:
        amount: Numeric value to convert.
        from_unit: Current unit of ``amount`` (e.g. "million").
        to_unit: Unit into which to convert (e.g. "billion").

    Returns:
        The converted monetary value in ``to_unit``.
    """

    return convert_unit(amount, from_unit, to_unit)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> float:
    """Compute a simple percentage: (``part`` / ``whole``) × 100.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.

    Returns:
        The resulting percentage as a floating-point number.
    """

    return compute_percentage(part, whole)


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments stored in the database."""

    return list_business_segments()


@_make_tool
def get_segment_cash_flow_tool(year: int, segment_name: str, output_unit: str) -> float:
    """Retrieve the operating-cash-flow figure for a single segment & year.

    Args:
        year: Fiscal year (e.g. 2011).
        segment_name: Business-segment name (case-insensitive).
        output_unit: Desired unit of measurement – "million" or "billion".

    Returns:
        Operating cash-flow amount expressed in ``output_unit``.
    """

    return get_segment_cash_flow(year, segment_name, output_unit)


# A *distractor* tool – not required for the optimal reasoning path ----------
@_make_tool
def get_eps_target_tool(year: int) -> float:
    """Return the earnings-per-share (EPS) target for the specified year.

    Args:
        year: Fiscal year of interest.

    Returns:
        EPS target expressed in USD per share.
    """

    return get_eps_target(year)


# ---------------------------------------------------------------------------
# Exported list consumed by `agent_runner.py`.
# ---------------------------------------------------------------------------

TOOLS = [
    get_performance_target_value_tool,
    aggregate_operating_cash_flow_tool,
    convert_unit_tool,
    compute_percentage_tool,
    list_business_segments_tool,
    get_segment_cash_flow_tool,
    get_eps_target_tool,
]