from __future__ import annotations

"""tool_proxy.py – bridges raw DB helpers in *tools_augmented.py* with
smolagents’ @tool interface so that agent_runner.py can import **TOOLS** and
run the LLM-powered agent.

Every public primitive in tools_augmented is re-exported here as a
smolagents-compatible tool function (suffix *_tool*).  The wrapped functions
merely forward their arguments; no additional logic is introduced.  A single
list **TOOLS** collects the decorated callables in a deterministic order so
that agent_runner.py can feed them to *ToolCallingAgent*.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_metrics_by_keyword,
    get_metric_id,
    list_years_for_metric_id,
    get_metric_amount_by_id,
    compute_absolute_difference,
    # Distractors / convenience helpers
    list_all_metric_names,
    list_top_n_metrics,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Return metric names whose *description* contains ``keyword`` (case-insensitive).

    Args:
        keyword: Sub-string to search for within metric names.
    Returns:
        Alphabetically-sorted list of matching metric names.
    """

    return search_metrics_by_keyword(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Map a human-readable ``metric_name`` to its internal *metric_id*.

    Args:
        metric_name: Exact metric description.
    Returns:
        Integer primary key or ``None`` if the metric is absent.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_id_tool(metric_id: int) -> List[int]:
    """List every fiscal year for which values exist for *metric_id*.

    Args:
        metric_id: Numeric primary key of the metric.
    Returns:
        Sorted list of fiscal years.
    """

    return list_years_for_metric_id(metric_id)


@_make_tool
def get_metric_amount_by_id_tool(metric_id: int, year: int) -> Optional[int]:
    """Retrieve the stored amount (signed, millions) for a metric/year pair.

    Args:
        metric_id: Numeric primary key.
        year: Fiscal year of interest.
    Returns:
        Signed integer amount or ``None`` if no data is recorded.
    """

    return get_metric_amount_by_id(metric_id, year)


@_make_tool
def compute_absolute_difference_tool(a: int, b: int) -> int:
    """Return the absolute difference |a − b| between two integers.

    Args:
        a: First integer.
        b: Second integer.
    Returns:
        Absolute value of the difference.
    """

    return compute_absolute_difference(a, b)

###############################################################################
# Supplementary / distraction helpers                                         #
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return *all* metric names in alphabetical order (potentially large)."""

    return list_all_metric_names()


@_make_tool
def list_top_n_metrics_tool(n: int = 5) -> List[str]:
    """Return the first *n* metric names alphabetically.

    Args:
        n: Number of names to return (default: 5).
    Returns:
        List of the first *n* metric names.
    """

    return list_top_n_metrics(n)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    search_metrics_by_keyword_tool,
    get_metric_id_tool,
    list_years_for_metric_id_tool,
    get_metric_amount_by_id_tool,
    compute_absolute_difference_tool,
    # Distractors / extras
    list_all_metric_names_tool,
    list_top_n_metrics_tool,
]
