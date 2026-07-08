from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the exact same set of domain-specific helper functions
defined inside *tools_augmented.py* but wrapped with the ``@tool`` decorator
from HuggingFace's *smolagents* library so that they can be consumed by a
``ToolCallingAgent``.

The agent_runner.py script simply does:

    from tool_proxy import TOOLS

Therefore we only need to make sure that a list called ``TOOLS`` containing
all wrapped tool callables is available at import time.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_subsidiaries_by_category,
    get_financial_metric,
    aggregate_metric_for_category,
    calculate_growth_rate,
    list_available_metrics,
    get_random_metric_sample,
)

# ---------------------------------------------------------------------------
# 1.   Mandatory tools (required for the optimal solution path)
# ---------------------------------------------------------------------------


@_make_tool
def list_subsidiaries_by_category_tool(category: str) -> List[str]:
    """Return the subsidiary names that belong to *category*.

    Args:
        category: Subsidiary category label, e.g. ``"property_and_casualty"``.

    Returns:
        A list of subsidiary names sorted alphabetically.
    """

    return list_subsidiaries_by_category(category)


@_make_tool
def get_financial_metric_tool(subsidiary_name: str, metric: str, year: int) -> float:
    """Fetch one *metric* value for a given subsidiary and fiscal year.

    Args:
        subsidiary_name: Exact subsidiary name stored in the DB.
        metric: Metric identifier (for example ``"statutory_surplus"``).
        year: Calendar year as an integer (e.g. ``2012``).

    Returns:
        The requested metric value expressed in USD millions.
    """

    return get_financial_metric(subsidiary_name, metric, year)


@_make_tool
def aggregate_metric_for_category_tool(category: str, metric: str, year: int) -> float:
    """Sum *metric* across **all** subsidiaries in *category* for *year*.

    Args:
        category: Subsidiary category (e.g. ``"property_and_casualty"``).
        metric: Metric identifier (e.g. ``"statutory_surplus"``).
        year: Calendar year.

    Returns:
        The aggregated metric value (USD millions).
    """

    return aggregate_metric_for_category(category, metric, year)


@_make_tool
def calculate_growth_rate_tool(new_value: float, old_value: float, as_percentage: bool = True) -> float:
    """Compute the growth rate from *old_value* to *new_value*.

    Args:
        new_value: Value for the newer period.
        old_value: Value for the older period.
        as_percentage: If ``True`` (default) multiply by 100 so the result is
            expressed as a percentage; if ``False`` return a decimal ratio.

    Returns:
        Growth rate as a percentage or decimal depending on *as_percentage*.
    """

    return calculate_growth_rate(new_value, old_value, as_percentage=as_percentage)

# ---------------------------------------------------------------------------
# 2.   Supplementary / distractor tools (not essential for the answer)
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metrics_tool(subsidiary_name: str) -> List[str]:
    """List the metric identifiers stored for *subsidiary_name*.

    Mostly a helper / distractor; not required for the main task.

    Args:
        subsidiary_name: Exact name of the subsidiary.

    Returns:
        A list of metric identifiers.
    """

    return list_available_metrics(subsidiary_name)


@_make_tool
def get_random_metric_sample_tool(year: int) -> Tuple[str, str, float]:
    """Return a random ``(subsidiary, metric, value)`` triple for *year*.

    This is intentionally irrelevant to the primary question and exists only
    to increase reasoning depth possibilities.

    Args:
        year: Calendar year to sample from.

    Returns:
        A tuple consisting of subsidiary name, metric name and its value (USD
        millions).
    """

    return get_random_metric_sample(year)


# ---------------------------------------------------------------------------
# 3.   Export list that agent_runner.py expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_subsidiaries_by_category_tool,
    get_financial_metric_tool,
    aggregate_metric_for_category_tool,
    calculate_growth_rate_tool,
    list_available_metrics_tool,
    get_random_metric_sample_tool,
]

__all__ = ["TOOLS"]