from __future__ import annotations

"""tool_proxy.py

This module exposes the **TOOLS** collection that `agent_runner.py` imports.
Every entry is a smolagents `Tool` object created via the `@tool` decorator
and internally delegates to the helper functions defined in
`tools_augmented.py`.

The wrappers are *thin* – they simply forward arguments and preserve the
original return types while adding rich docstrings so the LLM can discover
how to use them.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually hit the synthetic database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_categories,
    get_metrics_by_category,
    get_years_for_metric,
    fetch_metric_amount,
    describe_metric,
    get_quarterly_total,
)

###############################################################################
# 1. Public tool wrappers                                                     #
###############################################################################

@_make_tool
def list_metric_categories_tool() -> List[str]:
    """Return every metric *category* stored in the database.

    Returns:
        List[str]: Alphabetically-sorted category names, e.g.
        `["capital", "liquidity", "securitization"]`.
    """

    return list_metric_categories()


@_make_tool
def get_metrics_by_category_tool(category_name: str) -> List[str]:
    """List all metrics that belong to a given category.

    Args:
        category_name (str): Name of the category.  Matching is case-insensitive –
            for example "Securitization" and "securitization" are equivalent.

    Returns:
        List[str]: Metric names for the requested category, sorted alphabetically.
    """

    return get_metrics_by_category(category_name)


@_make_tool
def get_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years that contain data points for *metric_name*.

    Args:
        metric_name (str): Exact metric label (case-insensitive) – e.g.
            "proceeds from new securitizations".

    Returns:
        List[int]: Sorted list of years, e.g. `[2006, 2007, 2008]`.
    """

    return get_years_for_metric(metric_name)


@_make_tool
def fetch_metric_amount_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value (in **billions of USD**) for a metric & year.

    Args:
        metric_name (str): Metric whose value is requested.
        year (int): Fiscal year – e.g. `2008`.

    Returns:
        float: Monetary amount *in billions* of US-dollars.
    """

    return fetch_metric_amount(metric_name, year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – these are *not required* to answer the
# target question but are exposed to emulate a realistic, noisy environment.
# ---------------------------------------------------------------------------

@_make_tool
def describe_metric_tool(metric_name: str) -> str:
    """Provide a short textual description of *metric_name*.

    Args:
        metric_name (str): Metric whose description is requested.

    Returns:
        str: Human-readable sentence; may be generic if no specific blurb is
        available.
    """

    return describe_metric(metric_name)


@_make_tool
def get_quarterly_total_tool(metric_name: str, year: int) -> float:
    """Return the *sum* of all four quarters for a metric in a given year.

    Args:
        metric_name (str): Target metric.
        year (int): Fiscal year (e.g. 2009).

    Returns:
        float: Aggregate of Q1-Q4 amounts (billions of USD).  This is a
        distraction helper – not necessary for the main task.
    """

    return get_quarterly_total(metric_name, year)

###############################################################################
# 2. Exported tool list                                                       #
###############################################################################

TOOLS = [
    list_metric_categories_tool,
    get_metrics_by_category_tool,
    get_years_for_metric_tool,
    fetch_metric_amount_tool,
    describe_metric_tool,
    get_quarterly_total_tool,
]
