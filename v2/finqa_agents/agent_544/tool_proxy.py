from __future__ import annotations

"""tool_proxy.py
This module exposes the *exact* set of callable tools that exist in
`tools_augmented.py`, but wrapped with the `@_make_tool` decorator so that
HuggingFace's **smolagents** library can recognise and use them during agent
execution.

The list of exported tool objects is provided via the public variable
`TOOLS`, which is imported by `agent_runner.py`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# Domain-specific helpers that actually perform the work ---------------------
from tools_augmented import (
    get_metric_id,
    get_year_id,
    get_financing_amount,
    compute_ratio,
    list_metrics,
    get_total_adjustments,
)

###############################################################################
# Wrapper functions (decorated so smolagents can auto-generate JSON schemas)
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the surrogate *id* for the supplied metric name.

    Args:
        metric_name: Textual metric name, e.g. "securities borrowed".

    Returns:
        Integer primary-key id for the metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_year_id_tool(report_year: int) -> int:
    """Resolve a calendar year (e.g., 2010) to its internal id.

    Args:
        report_year: Four-digit calendar/reporting year.

    Returns:
        Integer primary-key id corresponding to *report_year*.
    """

    return get_year_id(report_year)


@_make_tool
def get_financing_amount_tool(metric_id: int, year_id: int) -> float:
    """Fetch the amount (in millions USD) for *(metric_id, year_id)*.

    Args:
        metric_id: Surrogate id obtained via ``get_metric_id_tool``.
        year_id:   Surrogate id obtained via ``get_year_id_tool``.

    Returns:
        Amount in millions of USD.
    """

    return get_financing_amount(metric_id, year_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *decimals* places.

    Args:
        numerator:   Value appearing on the top of the fraction.
        denominator: Value appearing on the bottom of the fraction. Must be non-zero.
        decimals:    How many decimal places to round to (default: 2).

    Returns:
        The rounded ratio.
    """

    return compute_ratio(numerator, denominator, decimals)


# -------------------------- supplementary / distractor ----------------------


@_make_tool
def list_metrics_tool(category: Optional[str] = None) -> List[str]:  # type: ignore[override]
    """Return active metric names, optionally filtered by *category*.

    Args:
        category: Optional category filter (e.g., "financing"). If ``None`` all metrics are returned.

    Returns:
        Alphabetically sorted list of metric names.
    """

    return list_metrics(category)


@_make_tool
def get_total_adjustments_tool(metric_id: int, year_id: int) -> float:
    """Sum of accounting adjustments for *(metric_id, year_id)*.

    Args:
        metric_id: Surrogate metric id.
        year_id:   Surrogate year id.

    Returns:
        Total adjustments (may be negative) expressed in millions USD.
    """

    return get_total_adjustments(metric_id, year_id)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_metric_id_tool,
    get_year_id_tool,
    get_financing_amount_tool,
    compute_ratio_tool,
    list_metrics_tool,
    get_total_adjustments_tool,
]