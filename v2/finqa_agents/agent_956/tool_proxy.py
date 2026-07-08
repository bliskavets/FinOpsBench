from __future__ import annotations

"""tool_proxy.py – expose database helper functions as *smolagents* tools

This module is imported by `agent_runner.py`.  It must therefore expose a
single public symbol – `TOOLS` – which is a list containing *smolagents* `Tool`
objects.  Each entry wraps one of the helper functions defined in
`tools_augmented.py` so that the LLM agent can call them via the
OpenAI-functions / JSON-schema interface.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helpers coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments as _list_segments,
    list_financial_metrics as _list_financial_metrics,
    get_segment_id as _get_segment_id,
    get_metric_id as _get_metric_id,
    list_years_for_segment_metric as _list_years_for_segment_metric,
    get_segment_metric_value as _get_segment_metric_value,
    get_industrial_packaging_sales as _get_industrial_packaging_sales,
    get_forest_products_assets as _get_forest_products_assets,
    get_random_segment_operating_profit as _get_random_segment_operating_profit,
)

###############################################################################
# Parameter-free discovery helpers – can be wrapped directly                  #
###############################################################################

list_segments_tool = _make_tool(_list_segments)
list_financial_metrics_tool = _make_tool(_list_financial_metrics)

###############################################################################
# Primary, task-relevant wrappers                                             #
###############################################################################

@_make_tool
def get_segment_id_tool(segment_name: str) -> Optional[int]:
    """Return the surrogate-key ID for a business segment.

    Args:
        segment_name: Human-readable segment name (e.g. "Industrial Packaging").

    Returns:
        Integer segment ID if the segment exists, otherwise ``None``.
    """

    return _get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Return the surrogate-key ID for a financial metric.

    Args:
        metric_name: Name of the metric (e.g. "sales", "operating_profit").

    Returns:
        Integer metric ID if the metric exists, otherwise ``None``.
    """

    return _get_metric_id(metric_name)


@_make_tool
def list_years_for_segment_metric_tool(segment_id: int, metric_id: int) -> List[int]:
    """List all fiscal years that contain data for a (segment, metric) pair.

    Args:
        segment_id: Surrogate-key ID obtained via ``get_segment_id_tool``.
        metric_id:  Surrogate-key ID obtained via ``get_metric_id_tool``.

    Returns:
        A sorted list of integer years, e.g. ``[2007, 2008, 2009]``.
    """

    return _list_years_for_segment_metric(segment_id, metric_id)


@_make_tool
def get_segment_metric_value_tool(segment_id: int, metric_id: int, year: int) -> Optional[int]:
    """Retrieve the numeric value for a (segment, metric, year) triple.

    Args:
        segment_id: Surrogate-key ID of the business segment.
        metric_id:  Surrogate-key ID of the financial metric.
        year:       Calendar year (e.g. 2008).

    Returns:
        The value in USD millions, or ``None`` if the record is absent.
    """

    return _get_segment_metric_value(segment_id, metric_id, year)


@_make_tool
def get_industrial_packaging_sales_tool(year: int) -> Optional[int]:
    """Return Industrial Packaging *sales* for the specified year.

    Args:
        year: Fiscal year (e.g. 2008).

    Returns:
        Net sales in USD millions, or ``None`` if unavailable.
    """

    return _get_industrial_packaging_sales(year)

###############################################################################
# Distractor / supplementary wrappers                                         #
###############################################################################

@_make_tool
def get_forest_products_assets_tool(year: int) -> Optional[int]:
    """Return Forest Products *assets* for a given fiscal year (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Asset value in USD millions, or ``None`` if the data is missing.
    """

    return _get_forest_products_assets(year)


@_make_tool
def get_random_segment_operating_profit_tool(year: int) -> Optional[int]:
    """Return the operating profit for a random segment (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Operating profit in USD millions, or ``None``.
    """

    return _get_random_segment_operating_profit(year)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    # Core tools required for the optimal reasoning chain
    list_segments_tool,
    list_financial_metrics_tool,
    get_segment_id_tool,
    get_metric_id_tool,
    list_years_for_segment_metric_tool,
    get_segment_metric_value_tool,
    get_industrial_packaging_sales_tool,
    # Extras / distractors
    get_forest_products_assets_tool,
    get_random_segment_operating_profit_tool,
]
