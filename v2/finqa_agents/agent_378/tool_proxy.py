from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every public helper from *tools_augmented.py* as a JSON-schema
compatible *smolagents* tool so that `agent_runner.py` can simply do:

    from tool_proxy import TOOLS

and obtain a list of ready-to-use Tool objects.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # decorator to register tools

from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_metric_value_by_id,
    get_rate_adjustment,
    list_economic_series_for_year,
    get_economic_figure,
)

# ---------------------------------------------------------------------------
#                       ──  WRAP LOW-LEVEL FUNCTIONS  ──
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return an alphabetically-sorted list of metric names stored in the
    finance database.

    Returns:
        List[str]: Metric names, e.g. ``["coupon"]``.
    """
    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Look-up the internal *metric_id* for a given metric name.

    Args:
        metric_name (str): A textual metric label such as ``"coupon"``.

    Returns:
        int: Primary-key identifier assigned to *metric_name*.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_metric_value_by_id_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value for a metric in a specific year.

    Args:
        metric_id (int): Identifier obtained via :pyfunc:`get_metric_id_tool`.
        year (int): Calendar year, e.g. ``2015``.

    Returns:
        float: The stored percentage value for that ``(metric_id, year)`` pair.
    """
    return get_metric_value_by_id(metric_id, year)


@_make_tool
def get_rate_adjustment_tool(year: int, adjustment_type: str) -> float:
    """Retrieve a signed rate-adjustment delta for a given year.

    Args:
        year (int): Calendar year (e.g. ``2015``).
        adjustment_type (str): Adjustment label, e.g. ``"rate_reduction_swaps"``.

    Returns:
        float: Adjustment in percentage-points (negative ⇒ borrowing rate decreases).
    """
    return get_rate_adjustment(year, adjustment_type)


# -----------------------------  Noise / extras  -----------------------------

@_make_tool
def list_economic_series_for_year_tool(year: int) -> List[str]:
    """List names of unrelated economic series stored for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        List[str]: Series names (irrelevant to the main finance task).
    """
    return list_economic_series_for_year(year)


@_make_tool
def get_economic_figure_tool(year: int, series_name: str) -> Optional[float]:  # noqa: D401
    """Return a single economic figure from the noise table.

    Args:
        year (int): Calendar year.
        series_name (str): Name produced by :pyfunc:`list_economic_series_for_year_tool`.

    Returns:
        float | None: Stored number, or ``None`` if absent.
    """
    return get_economic_figure(year, series_name)


# ---------------------------------------------------------------------------
#                              PUBLIC REGISTRY
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_metrics_tool,
    get_metric_id_tool,
    get_metric_value_by_id_tool,
    get_rate_adjustment_tool,
    list_economic_series_for_year_tool,
    get_economic_figure_tool,
]
