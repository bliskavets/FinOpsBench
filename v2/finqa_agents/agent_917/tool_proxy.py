from __future__ import annotations

"""tool_proxy.py – exposes the financial-analysis helpers as *smolagents* tools.

This module decorates the plain helper functions defined in *tools_augmented.py*
with the ``@smolagents.tools.tool`` decorator so that they can be used by any
``ToolCallingAgent`` (see *agent_runner.py*).

Only lightweight wrappers are added – all heavy lifting remains inside
*tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific helper functions (plain callables)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_company_metric_value,
    list_business_segments,
    get_segment_metric_value,
    compute_percentage_change,
)

###############################################################################
# 1) Discovery helpers
###############################################################################

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return an alphabetically sorted list of all high-level metric names.

    Returns:
        List[str]: e.g. ``["adjusted ebitda", "segment income", ...]``.
    """

    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric_name* (e.g. "segment income") to its ``metric_id``.

    Args:
        metric_name (str): Human-readable metric name as stored in the DB.

    Returns:
        int: Internal surrogate key used in the warehouse.
    """

    return get_metric_id(metric_name)

###############################################################################
# 2) Value retrieval helpers (company-wide & segment-level)
###############################################################################

@_make_tool
def get_company_metric_value_tool(metric_id: int, fiscal_year: int) -> float:
    """Return the *company-wide* value (in millions USD) of a metric/year.

    Args:
        metric_id (int): ID obtained via :pyfunc:`get_metric_id_tool`.
        fiscal_year (int): Four-digit fiscal year, e.g. ``2019``.

    Returns:
        float: Amount in **millions of USD**.
    """

    return get_company_metric_value(metric_id, fiscal_year)


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return all business segment names stored in the warehouse.

    Returns:
        List[str]: Business segment names (mostly a distractor for the task).
    """

    return list_business_segments()


@_make_tool
def get_segment_metric_value_tool(metric_id: int, fiscal_year: int, segment_name: str) -> float:
    """Return the *segment-specific* value (millions USD) of a metric/year.

    Args:
        metric_id (int): Internal metric identifier.
        fiscal_year (int): Fiscal year, e.g. ``2018``.
        segment_name (str): Business segment, e.g. "consumer packaging".

    Returns:
        float: Metric amount (millions USD) for the given segment.
    """

    return get_segment_metric_value(metric_id, fiscal_year, segment_name)

###############################################################################
# 3) Generic utility helpers
###############################################################################

@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, precision: int = 2) -> str:
    """Return the percentage change from *old_value* → *new_value*.

    Args:
        new_value (float): More recent value.
        old_value (float): Prior period value.
        precision (int, optional): Decimal places; default ``2``.

    Returns:
        str: Formatted percentage string like ``"4.84%"``.
    """

    return compute_percentage_change(new_value, old_value, precision)

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_metrics_tool,
    get_metric_id_tool,
    get_company_metric_value_tool,
    list_business_segments_tool,   # distractor
    get_segment_metric_value_tool, # distractor
    compute_percentage_change_tool,
]
