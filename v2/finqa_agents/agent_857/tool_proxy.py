from __future__ import annotations

"""Tool-proxy layer that adapts the raw helper functions in tools_augmented.py
into **smolagents-compatible** callable objects.  The public contract expected
by `agent_runner.py` is a module-level symbol called `TOOLS` – a list that holds
all decorated tool functions.

Each wrapper is annotated with `@_make_tool`, which turns the plain Python
function into a Tool instance that a `ToolCallingAgent` can invoke via the
OpenAI function-calling interface.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # smolagents decorator

# ---------------------------------------------------------------------------
# Import *domain logic* from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    list_available_metrics,
    get_region_financial_metric,
    get_region_gross_margin_million,
    get_region_margin_percent,
    compute_revenue_from_margin,
    get_region_revenue_million_if_available,
    get_random_news_headline,
)

###############################################################################
# Thin wrappers – one per underlying helper – so that smolagents can introspect
# the signature & docstring and auto-generate the JSON-schema presented to the
# LLM.  The bodies simply delegate to the real implementation.
###############################################################################


@_make_tool
def list_available_regions_tool() -> List[str]:
    """Return an alphabetically-sorted list of region names present in the DB.

    Returns:
        List[str]: Region identifiers such as "north america" or "asia".
    """

    return list_available_regions()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the metric identifiers that can be queried for any region/year.

    Returns:
        List[str]: Metric names (e.g. ``gross_margin_million``, ``margin_percent``).
    """

    return list_available_metrics()


@_make_tool
def get_region_financial_metric_tool(region: str, year: int, metric_name: str) -> float:
    """Generic lookup for a numeric metric value.

    Args:
        region (str): Geographic region (case-insensitive).
        year (int): Fiscal year (e.g. 2001).
        metric_name (str): Metric identifier as returned by
            `list_available_metrics_tool` (e.g. "gross_margin_million").

    Returns:
        float: Stored numeric value for the (region, year, metric) tuple.
    """

    return get_region_financial_metric(region, year, metric_name)


@_make_tool
def get_region_gross_margin_million_tool(region: str, year: int) -> float:
    """Fetch *gross-margin* in millions of USD for the given region and year.

    Args:
        region (str): Region name.
        year (int): Fiscal year.

    Returns:
        float: Gross-margin (millions USD).
    """

    return get_region_gross_margin_million(region, year)


@_make_tool
def get_region_margin_percent_tool(region: str, year: int) -> float:
    """Fetch gross-margin as a percentage of revenue for the region & year.

    Args:
        region (str): Region name.
        year (int): Fiscal year.

    Returns:
        float: Margin percentage (e.g. 25.0 means 25 %).
    """

    return get_region_margin_percent(region, year)


@_make_tool
def compute_revenue_from_margin_tool(gross_margin_million: float, margin_percent: float) -> float:
    """Compute revenue (in millions USD) from a gross-margin input.

    Args:
        gross_margin_million (float): Gross-margin expressed in millions.
        margin_percent (float): Margin percentage (0–100).

    Returns:
        float: Derived revenue in millions of USD.
    """

    return compute_revenue_from_margin(gross_margin_million, margin_percent)


@_make_tool
def get_region_revenue_million_if_available_tool(region: str, year: int) -> float:
    """Retrieve *revenue* directly when available for the specified region/year.

    Raises if the metric is absent, which is intentional for some combinations.

    Args:
        region (str): Region name.
        year (int): Fiscal year.

    Returns:
        float: Revenue in millions of USD when stored.
    """

    return get_region_revenue_million_if_available(region, year)


@_make_tool
def get_random_news_headline_tool(region: str) -> str:
    """Return an (irrelevant) recent news headline for flavour.

    Args:
        region (str): Region name.

    Returns:
        str: Most recent headline text or a fallback notice.
    """

    return get_random_news_headline(region)


# ---------------------------------------------------------------------------
# Public aggregate – this is what *agent_runner.py* imports -------------------
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_regions_tool,
    list_available_metrics_tool,
    get_region_financial_metric_tool,
    get_region_gross_margin_million_tool,
    get_region_margin_percent_tool,
    compute_revenue_from_margin_tool,
    get_region_revenue_million_if_available_tool,
    get_random_news_headline_tool,
]