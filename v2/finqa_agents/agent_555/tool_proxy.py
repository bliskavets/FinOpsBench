from __future__ import annotations

"""tool_proxy.py – bridge between *tools_augmented.py* and HuggingFace smol-agents
====================================================================================
This module exposes the database-access helpers defined in *tools_augmented.py*
through the `@smolagents.tools.tool` decorator so that `agent_runner.py` can load
and feed them to a `ToolCallingAgent`.

Every public function mentioned in the system-prompt (10 in total) is wrapped
below; the wrappers keep the same semantic signature but add the metadata that
smol-agents expects.
"""

from typing import List

from tools_augmented import (
    list_all_metric_names,
    pick_random_metric,
    get_unit_shipments_change_components,
    get_home_business_sales_change_components,
    get_worldwide_handset_market_change_components,
    get_segment_market_share_components,
    get_asp_decrease_components,
    aggregate_components,
    combine_percentages,
    get_metric_percentage,
)

from smolagents.tools import tool as _make_tool  # decorator factory

###############################################################################
# 1) *Exploration* helpers
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return a list with *all* business-metric names present in the finance DB.

    Returns:
        List[str]: Metric names (alphabetically sorted).
    """

    return list_all_metric_names()


@_make_tool
def pick_random_metric_tool() -> str:
    """Return a random metric name from the database (purely exploratory)."""

    return pick_random_metric()


###############################################################################
# 2) *Level-1* – component fetchers for individual metrics
###############################################################################


@_make_tool
def get_unit_shipments_change_components_tool() -> List[int]:
    """Return the component integers for *unit_shipments_change* (sum = 27)."""

    return get_unit_shipments_change_components()


@_make_tool
def get_home_business_sales_change_components_tool() -> List[int]:
    """Return component integers for *home_business_sales_change* (sum = 16)."""

    return get_home_business_sales_change_components()


@_make_tool
def get_worldwide_handset_market_change_components_tool() -> List[int]:
    """Return component integers for *worldwide_handset_market_change* (sum = 16)."""

    return get_worldwide_handset_market_change_components()


@_make_tool
def get_segment_market_share_components_tool() -> List[int]:
    """Return component integers for *segment_market_share* (sum = 14)."""

    return get_segment_market_share_components()


@_make_tool
def get_asp_decrease_components_tool() -> List[int]:
    """Return component integers for the *asp_decrease* distractor metric."""

    return get_asp_decrease_components()


###############################################################################
# 3) *Level-2* – aggregation utilities
###############################################################################


@_make_tool
def aggregate_components_tool(values: List[int]) -> int:
    """Sum a list of integers that represent the *components* of a metric.

    Args:
        values: List of integers obtained from a *_components_tool function.
    Returns:
        The integer sum of *values*.
    """

    return aggregate_components(values)


@_make_tool
def combine_percentages_tool(values: List[int]) -> int:
    """Sum already-aggregated metric percentages to form a consolidated figure.

    Args:
        values: List of integer percentages (e.g. [27, 16, 16, 14]).
    Returns:
        The consolidated percentage (e.g. 73).
    """

    return combine_percentages(values)


###############################################################################
# 4) Convenience one-shot getter
###############################################################################


@_make_tool
def get_metric_percentage_tool(metric_name: str) -> int:
    """Return the *total* percentage for an arbitrary metric in one hop.

    Args:
        metric_name: Name of the metric (case-sensitive).
    Returns:
        Integer percentage corresponding to *metric_name*.
    """

    return get_metric_percentage(metric_name)


###############################################################################
# 5) Public export expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_metric_names_tool,
    pick_random_metric_tool,
    get_unit_shipments_change_components_tool,
    get_home_business_sales_change_components_tool,
    get_worldwide_handset_market_change_components_tool,
    get_segment_market_share_components_tool,
    get_asp_decrease_components_tool,
    aggregate_components_tool,
    combine_percentages_tool,
    get_metric_percentage_tool,
]
