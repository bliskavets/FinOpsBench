from __future__ import annotations

"""tool_proxy.py
This module exposes the exact same high-level tools that exist in
`tools_augmented.py`, but wrapped with the `@tool` decorator provided by the
*smolagents* library so that they can be consumed by `agent_runner.py` (and any
other smolagents-compatible driver).

Only lightweight wrappers are defined – all business logic lives in
`tools_augmented.py`.  The TOOLS list (exported at the bottom) aggregates every
wrapped function in a single iterable that the runner imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_metric_id,
    get_metric_value,
    compute_delta,
    list_metric_synonyms,
    list_metrics_by_category,
    year_over_year_growth,
)

###############################################################################
# Core tools – required for the primary reasoning path
###############################################################################


@_make_tool
def find_metric_id_tool(metric_name_or_synonym: str) -> int:  # noqa: D401
    """Resolve the internal *metric_id* for a given metric name or synonym.

    Args:
        metric_name_or_synonym: Canonical metric name (e.g.,
            "total trade receivables net") **or** any registered synonym
            (case-insensitive).

    Returns:
        Integer identifier that uniquely represents the metric in the database.
    """

    return find_metric_id(metric_name_or_synonym)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:  # noqa: D401
    """Retrieve the recorded amount (in millions) for a metric and fiscal year.

    Args:
        metric_id: Identifier obtained via ``find_metric_id_tool``.
        year:      Fiscal year to query (e.g., ``2016``).

    Returns:
        Amount expressed in millions of dollars.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def compute_delta_tool(current: float, prior: float) -> float:  # noqa: D401
    """Return *current − prior* (in millions).

    Args:
        current: Current-period amount.
        prior:   Prior-period amount.

    Returns:
        Difference expressed in millions (positive ⇒ increase, negative ⇒ decrease).
    """

    return compute_delta(current, prior)

###############################################################################
# Supplementary / distraction tools – not essential but surfaced to the agent
###############################################################################


@_make_tool
def list_metric_synonyms_tool(metric_name: str) -> List[str]:  # noqa: D401
    """List every registered synonym for a canonical metric name.

    Args:
        metric_name: Canonical metric name.

    Returns:
        Alphabetically-sorted list of synonyms.
    """

    return list_metric_synonyms(metric_name)


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """Return canonical metric names that fall under a statement category.

    Args:
        category: Category label (e.g., ``"balance sheet"``).

    Returns:
        List of metric names in the specified category.
    """

    return list_metrics_by_category(category)


@_make_tool
def year_over_year_growth_tool(metric_name: str, start_year: int, end_year: int) -> float:  # noqa: D401
    """Convenience helper that computes the change in a metric between two years.

    Args:
        metric_name: Canonical name or synonym of the metric.
        start_year:  Prior fiscal year.
        end_year:    Current fiscal year.

    Returns:
        ``value(end_year) - value(start_year)`` in millions.
    """

    return year_over_year_growth(metric_name, start_year, end_year)

###############################################################################
# Public export expected by `agent_runner.py`
###############################################################################

TOOLS = [
    find_metric_id_tool,
    get_metric_value_tool,
    compute_delta_tool,
    # Supplementary tools below – add noise / flexibility
    list_metric_synonyms_tool,
    list_metrics_by_category_tool,
    year_over_year_growth_tool,
]
