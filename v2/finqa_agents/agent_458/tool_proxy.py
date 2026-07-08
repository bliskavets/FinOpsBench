from __future__ import annotations

"""tool_proxy.py – Thin wrappers that expose *tools_augmented* functions
as smolagents-compatible tools.

The @_make_tool decorator from `smolagents.tools` inspects a function’s
signature & docstring to auto-generate an OpenAI-functions schema.  We therefore
wrap each public helper in `tools_augmented.py` with a *very explicit*
interface and docstring – **never** expose raw SQL or file paths, only the
high-level semantics.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool  # decorator expected by smolagents

# Domain-specific primitives --------------------------------------------------
from tools_augmented import (
    search_segment_by_keyword as _search_segment_by_keyword,
    list_years_for_segment as _list_years_for_segment,
    list_metrics_for_segment_year as _list_metrics_for_segment_year,
    get_metric_value as _get_metric_value,
    get_latest_backlog as _get_latest_backlog,
    random_finance_quote as _random_finance_quote,
)

###############################################################################
# Wrapper functions – each one adds a crystal-clear docstring so that
# `smolagents` can infer JSON schemas without ambiguity.
###############################################################################


@_make_tool
def search_segment_by_keyword_tool(keyword: str) -> List[List[Union[int, str]]]:
    """Find business-segment identifiers whose name contains *keyword*.

    Args:
        keyword: Case-insensitive substring to search for (e.g. "space").
    Returns:
        A list where every element is ``[segment_id, segment_name]``.
        Example::
            [[3, "Space Systems"], [7, "Space Services"]]
        An empty list means no match.
    """
    return [[sid, name] for sid, name in _search_segment_by_keyword(keyword)]


@_make_tool
def list_years_for_segment_tool(segment_id: int, start_year: int, end_year: int) -> List[int]:
    """List fiscal years that have *any* metric stored for the segment.

    Args:
        segment_id: Identifier returned by ``search_segment_by_keyword_tool``.
        start_year: First fiscal year in the inclusive window.
        end_year: Last fiscal year in the inclusive window.
    Returns:
        Sorted list of fiscal years (integers).  Can be empty when no data
        exists for the requested range.
    """
    return _list_years_for_segment(segment_id, start_year, end_year)


@_make_tool
def list_metrics_for_segment_year_tool(segment_id: int, fiscal_year: int) -> List[str]:
    """Enumerate which metric names exist for a (segment, year) tuple.

    Args:
        segment_id: Business-segment identifier.
        fiscal_year: Year of interest (e.g. 2015).
    Returns:
        Alphabetically-sorted list of metric names (strings) such as
        ``["net_sales", "operating_profit", "operating_margin"]``.
    """
    return _list_metrics_for_segment_year(segment_id, fiscal_year)


@_make_tool
def get_metric_value_tool(segment_id: int, fiscal_year: int, metric_name: str) -> float:
    """Retrieve the numeric value of a specific metric.

    Args:
        segment_id: Business-segment identifier.
        fiscal_year: Year of interest (e.g. 2016).
        metric_name: Metric name such as "operating_profit".
    Returns:
        The metric value as a floating point number.
    """
    return float(_get_metric_value(segment_id, fiscal_year, metric_name))


# ---------------------------------------------------------------------------
# Two supplementary / decoy helpers – they are *not* needed for the optimal
# solution but increase the action space and mirror the published interface.
# ---------------------------------------------------------------------------

@_make_tool
def get_latest_backlog_tool(segment_name: str) -> float:
    """Return the backlog_at_year_end metric for the most recent year.

    Args:
        segment_name: Exact segment name (case-insensitive).
    Returns:
        Backlog value (float, millions USD).
    """
    return float(_get_latest_backlog(segment_name))


@_make_tool
def random_finance_quote_tool() -> str:
    """Return a random corporate-finance quote (pure flavour)."""
    return _random_finance_quote()


###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    search_segment_by_keyword_tool,
    list_years_for_segment_tool,
    list_metrics_for_segment_year_tool,
    get_metric_value_tool,
    get_latest_backlog_tool,
    random_finance_quote_tool,
]