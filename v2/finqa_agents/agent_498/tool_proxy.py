from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the exact same finance-domain helpers from *tools_augmented.py* as
smolagents-compatible tools so that *agent_runner.py* can import the `TOOLS`
list and pass it straight to a `ToolCallingAgent`.

The only subtle requirement is that **every** function decorated with
`@smolagents.tools.tool` must have a *complete* Google-style or NumPy-style
(or reStructuredText) docstring listing **all** arguments and the return
value – otherwise smolagents will raise a `DocstringParsingException` when it
attempts to auto-generate the JSON schema the OpenAI API expects.
"""

from typing import List

from tools_augmented import (
    fetch_financial_amount,
    diff,
    percent,
    percent_change,
    list_all_segments,
    list_metrics_for_segment,
    average_metric_across_segments,
)

# `tool` decorator turns a plain function into a smolagents Tool object
from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers (thin pass-throughs to the underlying implementation)         #
###############################################################################


@_make_tool
def fetch_financial_amount_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Return the numeric amount for a <segment, metric, year> triple.

    Args:
        segment_name: Name of the business segment (e.g. "IS&GS").
        metric_name:  Financial metric name (e.g. "net_sales").
        year:         Fiscal year of interest (e.g. 2013).

    Returns:
        The requested amount expressed in *millions of USD*.
    """

    return fetch_financial_amount(segment_name, metric_name, year)


@_make_tool
def diff_tool(new_value: float, old_value: float) -> float:
    """Return *new_value − old_value*.

    Args:
        new_value: The later/comparison value.
        old_value: The baseline/earlier value that will be subtracted from
            *new_value*.

    Returns:
        The arithmetic difference (`new_value - old_value`) as a float.
    """

    return diff(new_value, old_value)


@_make_tool
def percent_tool(part: float, whole: float) -> float:
    """Compute a percentage.

    Args:
        part:  Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.

    Returns:
        `(part / whole) * 100.0` as a float.
    """

    return percent(part, whole)


@_make_tool
def percent_change_tool(
    segment_name: str,
    metric_name: str,
    start_year: int,
    end_year: int,
    decimal_places: int = 1,
) -> str:
    """Return the formatted percent change for a metric between two years.

    Args:
        segment_name: Business segment name (e.g. "IS&GS").
        metric_name:  Financial metric name (e.g. "net_sales").
        start_year:   Baseline fiscal year (denominator).
        end_year:     Comparison fiscal year (numerator).
        decimal_places: Number of decimal places to include in the formatted
            string (default is **1**, matching typical SEC filing style).

    Returns:
        A string like "-5.4%" representing the percent change from
        *start_year* → *end_year*.
    """

    return percent_change(segment_name, metric_name, start_year, end_year, decimal_places)


@_make_tool
def list_all_segments_tool() -> List[str]:
    """List every business segment stored in the database.

    Args:
        None

    Returns:
        A list of segment names sorted alphabetically.
    """

    return list_all_segments()


@_make_tool
def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
    """List the distinct financial metrics available for a segment.

    Args:
        segment_name: Name of the business segment whose metrics you wish to
            inspect.

    Returns:
        A list of metric names (e.g. ["net_sales", "operating_profit", ...]).
    """

    return list_metrics_for_segment(segment_name)


@_make_tool
def average_metric_across_segments_tool(metric_name: str, year: int) -> float:
    """Return the average value of a metric across *all* segments for a year.

    Args:
        metric_name: Financial metric (e.g. "net_sales").
        year:        Fiscal year whose cross-segment average you want.

    Returns:
        The average amount (float, millions of USD).  Primarily a distraction
        tool but occasionally handy for context.
    """

    return average_metric_across_segments(metric_name, year)

###############################################################################
# Public registry ----------------------------------------------------------- #
###############################################################################

TOOLS = [
    fetch_financial_amount_tool,
    diff_tool,
    percent_tool,
    percent_change_tool,
    list_all_segments_tool,
    list_metrics_for_segment_tool,
    average_metric_across_segments_tool,
]
