"""tool_proxy.py
Expose the same business-oriented helper functions that exist in
`tools_augmented.py` as *smolagents*-compatible tools so that
`agent_runner.py` can import and use them.

Only lightweight wrappers are created here – **all real work** is delegated
to the functions in `tools_augmented.py`.
"""

from __future__ import annotations

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    list_years_for_metric,
    get_metric_value_for_year,
    compute_average,
    # distraction / auxiliary helpers
    list_metrics_by_category,
    get_random_metric_value_for_year,
)

###############################################################################
# Wrap each helper with the @_make_tool decorator so *smolagents* can generate
# a JSON schema for function-calling.  All parameters are documented – this is
# required by smolagents.
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a human-readable metric name.

    Args:
        metric_name: Textual name of the metric (e.g. "tax_benefit").

    Returns:
        Integer *metric_id* uniquely identifying the metric in the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List fiscal years that contain a value for the specified metric.

    Args:
        metric_id: Identifier obtained via ``get_metric_id``.

    Returns:
        Chronologically-ascending list of fiscal years, e.g. ``[2007, 2008, 2009]``.
    """

    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_for_year_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value (in millions) for *metric_id* in *year*.

    Args:
        metric_id: Internal identifier of the metric.
        year: Four-digit fiscal year (e.g. 2009).

    Returns:
        Metric value expressed in millions of USD.
    """

    return get_metric_value_for_year(metric_id, year)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of ``numbers`` rounded to two decimals.

    Args:
        numbers: A non-empty list of floats.

    Returns:
        Arithmetic mean, rounded to two decimal places.
    """

    return compute_average(numbers)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – not needed for the optimal solution but
# exposed here to mirror the full public surface.
# ---------------------------------------------------------------------------


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """Return all metric names that belong to *category*.

    Args:
        category: Category label such as "equity_comp", "taxation", etc.

    Returns:
        List of metric names under the supplied category.
    """

    return list_metrics_by_category(category)


@_make_tool
def get_random_metric_value_for_year_tool(year: int) -> Dict[str, Any]:
    """Return one random (metric, value) pair for the specified year.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Dictionary with keys ``metric`` (str) and ``value`` (float).
    """

    return get_random_metric_value_for_year(year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_metric_id_tool,
    list_years_for_metric_tool,
    get_metric_value_for_year_tool,
    compute_average_tool,
    # distraction helpers
    list_metrics_by_category_tool,
    get_random_metric_value_for_year_tool,
]
