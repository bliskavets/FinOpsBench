from __future__ import annotations

"""tool_proxy.py – bridges the raw helpers in *tools_augmented.py* with
`smolagents`.  The file exposes a list named `TOOLS` containing *callable* tool
objects created via the `@_make_tool` decorator so that `agent_runner.py` can
import and pass them to the agent.

Each wrapper is a thin façade around the corresponding function in
`tools_augmented.py`; its only job is to provide the Google-style docstring so
that *smolagents* can automatically derive the JSON-schema for tool calls.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_quarterly_data,
    get_total_net_sales,
    get_total_operating_profit,
    compute_operating_margin,
    calculate_average,
    # distraction helpers
    get_yearly_summary_metric,
    get_metric_description,
)

###############################################################################
# Tool wrappers – one small, documented wrapper around every raw helper
###############################################################################

@_make_tool
def list_years_with_quarterly_data_tool(segment_name: str, start_year: int, end_year: int) -> List[int]:
    """Return fiscal years that have quarterly data for *segment_name*.

    Args:
        segment_name (str): Name of the business segment (e.g. "Aeronautics").
        start_year (int):   First year of the inclusive range.
        end_year (int):     Final year of the inclusive range.

    Returns:
        List[int]: Sorted list of fiscal years for which **quarterly** rows
        exist in the database for the requested segment.
    """
    return list_years_with_quarterly_data(segment_name, start_year, end_year)


@_make_tool
def get_total_net_sales_tool(segment_name: str, year: int) -> float:
    """Aggregate quarterly *net sales* to an annual total.

    Args:
        segment_name (str): Name of the business segment.
        year (int):         Fiscal year whose sales are requested.

    Returns:
        float: Total annual net sales (same monetary units as stored).
    """
    return get_total_net_sales(segment_name, year)


@_make_tool
def get_total_operating_profit_tool(segment_name: str, year: int) -> float:
    """Aggregate quarterly operating profit to an annual total.

    Args:
        segment_name (str): Name of the business segment.
        year (int):         Fiscal year whose operating profit is requested.

    Returns:
        float: Total annual operating profit.
    """
    return get_total_operating_profit(segment_name, year)


@_make_tool
def compute_operating_margin_tool(total_net_sales: float, total_operating_profit: float) -> float:
    """Calculate operating margin (%) from annual totals.

    Args:
        total_net_sales (float): Annual net-sales value.
        total_operating_profit (float): Annual operating-profit value.

    Returns:
        float: Operating margin expressed as a percentage, rounded to one
        decimal place (e.g. 11.1).
    """
    return compute_operating_margin(total_net_sales, total_operating_profit)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of the supplied *values*.

    Args:
        values (List[float]): Numeric values to average.

    Returns:
        float: Mean of the list rounded to one decimal place.
    """
    return calculate_average(values)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools – not strictly required but exported to
# mirror the full set present in tools_augmented.py so tests can call them.
# ---------------------------------------------------------------------------

@_make_tool
def get_yearly_summary_metric_tool(segment_name: str, year: int, metric_name: str) -> Optional[float]:
    """Fetch a yearly-summary metric (may return *None*).

    Args:
        segment_name (str): Business segment name.
        year (int):         Fiscal year.
        metric_name (str):  One of ``net_sales``, ``operating_profit`` or
                            ``backlog``.

    Returns:
        Optional[float]: Requested metric or *None* if unavailable.
    """
    return get_yearly_summary_metric(segment_name, year, metric_name)


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the textual description associated with a financial metric.

    Args:
        metric_name (str): Metric whose description is requested.

    Returns:
        str: Human-readable description of the metric.
    """
    return get_metric_description(metric_name)

# ---------------------------------------------------------------------------
# Public list imported by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_years_with_quarterly_data_tool,
    get_total_net_sales_tool,
    get_total_operating_profit_tool,
    compute_operating_margin_tool,
    calculate_average_tool,
    get_yearly_summary_metric_tool,
    get_metric_description_tool,
]
