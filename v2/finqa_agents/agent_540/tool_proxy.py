from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
A very thin *adapter* layer that exposes the real implementations found in
`tools_augmented.py` as *smolagents* compatible tools.  The only job of this
file is to:

1. Decorate each callable with `@smolagents.tools.tool` so that the framework
   can auto-generate the JSON-schema it needs for tool calling.
2. Collect every decorated function into a list called `TOOLS` that the
   `agent_runner.py` script imports.

No additional logic lives here; everything is delegated to the functions inside
`tools_augmented.py`.
-------------------------------------------------------------------------------
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export real implementations from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_all_fiscal_years as _get_all_fiscal_years,
    find_fiscal_year_id as _find_fiscal_year_id,
    list_financial_metrics as _list_financial_metrics,
    find_metric_id as _find_metric_id,
    get_metric_value as _get_metric_value,
    get_metric_value_by_name as _get_metric_value_by_name,
    calculate_percentage_change as _calculate_percentage_change,
    pretty_format_percentage as _pretty_format_percentage,
    # distraction / auxiliary utilities
    list_business_segments as _list_business_segments,
    get_segment_sales as _get_segment_sales,
    get_total_segment_sales as _get_total_segment_sales,
    calculate_absolute_change as _calculate_absolute_change,
    calculate_cagr as _calculate_cagr,
)

###############################################################################
# Wrapper functions – the doc-strings double as the tools' public contract    #
###############################################################################


@_make_tool
def get_all_fiscal_years() -> List[int]:
    """Return every fiscal year present in the synthetic finance database.

    Returns:
        A list of fiscal years sorted in ascending order, e.g. ``[2001, 2002]``.
    """

    return _get_all_fiscal_years()


@_make_tool
def find_fiscal_year_id(year: int) -> Optional[int]:
    """Map a calendar *year* to the surrogate-key ID used internally.

    Args:
        year: Calendar year (e.g., ``2003``).
    Returns:
        Integer ID if the year exists, otherwise ``None``.
    """

    return _find_fiscal_year_id(year)


@_make_tool
def list_financial_metrics() -> List[str]:
    """List every recognised financial metric recorded in the database.

    Returns:
        A list like ``["net sales", "net income", ...]`` ordered alphabetically.
    """

    return _list_financial_metrics()


@_make_tool
def find_metric_id(metric_name: str) -> Optional[int]:
    """Resolve a metric name (case-insensitive) to its primary-key ID.

    Args:
        metric_name: For example ``"net sales"``.
    Returns:
        The metric's ID or ``None`` if not found.
    """

    return _find_metric_id(metric_name)


@_make_tool
def get_metric_value(fiscal_year_id: int, metric_id: int) -> Optional[float]:
    """Retrieve the numeric value (in millions) for the given year/metric IDs.

    Args:
        fiscal_year_id: ID obtained from :func:`find_fiscal_year_id`.
        metric_id:      ID obtained from :func:`find_metric_id`.
    Returns:
        The value as a float or ``None`` when the combination is absent.
    """

    return _get_metric_value(fiscal_year_id, metric_id)


@_make_tool
def get_metric_value_by_name(year: int, metric_name: str) -> Optional[float]:
    """Convenience wrapper that combines the two look-ups year ➜ value.

    Args:
        year: Calendar year, e.g., ``2004``.
        metric_name: Metric you want, e.g., ``"net sales"``.
    Returns:
        The requested value in millions or ``None`` if not available.
    """

    return _get_metric_value_by_name(year, metric_name)


@_make_tool
def calculate_percentage_change(base_value: float, new_value: float) -> float:
    """Compute ``((new_value − base_value) / base_value) × 100`` with no rounding.

    Args:
        base_value: Starting value (denominator).
        new_value:  Ending value.
    Returns:
        Raw percentage change as a float.
    """

    return _calculate_percentage_change(base_value, new_value)


@_make_tool
def pretty_format_percentage(value: float, decimals: int = 0) -> str:
    """Format a numeric percentage into a human-readable string.

    Args:
        value:    Raw percentage value.
        decimals: Number of decimal places to keep after rounding.
    Returns:
        A string like ``"9%"`` or ``"8.74%"``.
    """

    return _pretty_format_percentage(value, decimals)


# ---------------------------- Additional / noise tools ----------------------------


@_make_tool
def list_business_segments() -> List[str]:
    """Return the list of corporate segments (primarily distraction)."""

    return _list_business_segments()


@_make_tool
def get_segment_sales(segment_name: str, year: int) -> Optional[float]:
    """Retrieve sales for a single business segment in a given fiscal year.

    Args:
        segment_name: Name of the segment, case-insensitive.
        year:         Calendar year.
    Returns:
        Segment-level sales (millions) or ``None``.
    """

    return _get_segment_sales(segment_name, year)


@_make_tool
def get_total_segment_sales(year: int) -> float:
    """Sum the sales of *all* segments for a specified fiscal year.

    Args:
        year: Calendar year.
    Returns:
        Total segment sales in millions.
    """

    return _get_total_segment_sales(year)


@_make_tool
def calculate_absolute_change(base_value: float, new_value: float) -> float:
    """Return ``new_value − base_value``.

    Args:
        base_value: Starting value.
        new_value:  Ending value.
    Returns:
        Absolute difference (could be negative).
    """

    return _calculate_absolute_change(base_value, new_value)


@_make_tool
def calculate_cagr(start_value: float, end_value: float, num_years: int) -> float:
    """Compute the Compound Annual Growth Rate (CAGR).

    Args:
        start_value: Starting value (must be positive).
        end_value:   Ending value.
        num_years:   Number of periods between the two values.
    Returns:
        CAGR expressed as a percentage (e.g., ``7.2`` for 7.2%).
    """

    return _calculate_cagr(start_value, end_value, num_years)


# ---------------------------------------------------------------------------
# Public list of tools consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_all_fiscal_years,
    find_fiscal_year_id,
    list_financial_metrics,
    find_metric_id,
    get_metric_value,
    get_metric_value_by_name,
    calculate_percentage_change,
    pretty_format_percentage,
    list_business_segments,
    get_segment_sales,
    get_total_segment_sales,
    calculate_absolute_change,
    calculate_cagr,
]

__all__ = ["TOOLS"]