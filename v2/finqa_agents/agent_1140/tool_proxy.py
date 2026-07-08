from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-analysis helper functions contained in *tools_augmented.py*
through the `@tool` decorator expected by **HuggingFace smolagents**.  The
resulting list of decorated callables is published as the module-level
variable `TOOLS`, which *agent_runner.py* imports and feeds into the
`ToolCallingAgent` constructor.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_metric_alias,
    list_years_for_metric,
    get_metric_value,
    calculate_average,
    fetch_metric_series,
    # Distractors / exploratory helpers
    list_all_metrics,
    sample_metric_snapshot,
    guess_growth_rate,
)

###############################################################################
# Core task-relevant tools                                                    #
###############################################################################

@_make_tool
def resolve_metric_alias_tool(alias: str) -> int:  # noqa: D401
    """Resolve a human-readable *alias* to its internal **metric_id**.

    Args:
        alias: Any recognised name or synonym for a metric (case-insensitive),
            e.g. "net pension cost", "service cost".

    Returns:
        The integer metric_id used inside the database.
    """
    return resolve_metric_alias(alias)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List every calendar year that contains data for *metric_id*.

    Args:
        metric_id: Identifier obtained via :pyfunc:`resolve_metric_alias_tool`.

    Returns:
        A sorted list of years, e.g. ``[2017, 2018, 2019]``.
    """
    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, calendar_year: int) -> float:
    """Retrieve the numeric value of a metric for a specific year.

    Args:
        metric_id: Metric identifier.
        calendar_year: Four-digit calendar year (e.g. 2019).

    Returns:
        The metric value (millions of USD).
    """
    return get_metric_value(metric_id, calendar_year)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: Non-empty list of numbers.

    Returns:
        The average (same units as the input values).
    """
    return calculate_average(values)


@_make_tool
def fetch_metric_series_tool(alias: str, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Convenience wrapper: fetch a (year, value) series for *alias*.

    Args:
        alias: Human-readable metric alias.
        start_year: Inclusive starting year.
        end_year: Inclusive ending year.

    Returns:
        List of ``(year, value)`` tuples ordered by year.
    """
    return fetch_metric_series(alias, start_year, end_year)

###############################################################################
# Distractor / exploratory tools – not required for the optimal solution      #
###############################################################################

@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return the canonical names of *all* metrics in the database (noise).

    Returns:
        Alphabetically sorted list of metric names.
    """
    return list_all_metrics()


@_make_tool
def sample_metric_snapshot_tool(year: int) -> Dict[str, float]:
    """Return a mapping {metric_name: value} for **all** metrics in *year*.

    Args:
        year: Calendar year of interest.

    Returns:
        Dictionary mapping metric names to their values for the given year.
    """
    return sample_metric_snapshot(year)


@_make_tool
def guess_growth_rate_tool(alias: str, start_year: int, end_year: int) -> float:
    """Naïve CAGR estimator for a metric (purely exploratory).

    Args:
        alias: Metric alias.
        start_year: First year in the window.
        end_year: Last year in the window.

    Returns:
        Compound annual growth rate expressed as a decimal (e.g. 0.05 → 5 %).
    """
    return guess_growth_rate(alias, start_year, end_year)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    resolve_metric_alias_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    calculate_average_tool,
    fetch_metric_series_tool,
    # Distractors – still exposed so that the agent *could* call them
    list_all_metrics_tool,
    sample_metric_snapshot_tool,
    guess_growth_rate_tool,
]
