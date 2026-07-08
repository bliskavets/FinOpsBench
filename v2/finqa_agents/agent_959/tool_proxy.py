from __future__ import annotations

"""tool_proxy.py

Expose the exact same toolbox that exists in ``tools_augmented.py`` but wrapped
with the ``@_make_tool`` decorator from *smolagents* so that the agent built in
agent_runner.py can call them.  Every public tool **must** have a docstring that
includes a description for *every* argument – otherwise *smolagents* will raise
an exception when it attempts to derive the JSON schema for the function
signature.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_segments,
    list_metrics_for_segment,
    get_available_years_for_metric,
    get_metric_value,
    calculate_growth_rate,
    list_contract_awards,
    get_total_award_value,
)

###############################################################################
#                               Core tools                                    #
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return every business-segment name stored in the synthetic database.

    Args:
        None
    Returns:
        A lexicographically-sorted list of segment names, e.g. ::

            ["Ingalls", "Newport News", "Technical Solutions", ...]
    """

    return list_all_segments()


@_make_tool
def list_metrics_for_segment_tool(segment: str) -> List[str]:
    """List the financial metrics recorded for a given business segment.

    Args:
        segment: Exact name of the segment (for example ``"Technical Solutions"``).
    Returns:
        A lexicographically-sorted list of metric identifiers available for the
        specified segment, e.g. ::

            ["backlog", "operating_income", "revenue"]
    """

    return list_metrics_for_segment(segment)


@_make_tool
def get_available_years_for_metric_tool(segment: str, metric: str) -> List[int]:
    """Return fiscal years for which *metric* exists for *segment*.

    Args:
        segment: Business-segment name (e.g. ``"Technical Solutions"``).
        metric: Metric identifier (e.g. ``"operating_income"``).
    Returns:
        A **sorted** list of fiscal-year integers, for example ``[2016, 2017, 2018]``.
    """

    return get_available_years_for_metric(segment, metric)


@_make_tool
def get_metric_value_tool(segment: str, metric: str, year: int) -> float:
    """Fetch the numeric value (in millions USD) for *(segment, metric, year)*.

    Args:
        segment: Segment name (e.g. ``"Technical Solutions"``).
        metric: Metric identifier (e.g. ``"operating_income"``).
        year: Fiscal year of interest (e.g. ``2018``).
    Returns:
        The requested value expressed **in millions of USD**.
    """

    return get_metric_value(segment, metric, year)


@_make_tool
def calculate_growth_rate_tool(previous_value: float, current_value: float, precision: int = 1) -> str:
    """Calculate percentage growth from *previous_value* to *current_value*.

    Args:
        previous_value: Baseline numeric value.
        current_value: Current numeric value.
        precision: Number of decimal places to include in the formatted
            percentage (default = ``1``).
    Returns:
        Growth rate formatted with a trailing percent sign, e.g. ``"52.4%"``.
    """

    return calculate_growth_rate(previous_value, current_value, precision)

###############################################################################
#                        Distractor / supplementary tools                     #
###############################################################################


@_make_tool
def list_contract_awards_tool(segment: str, year: Optional[int] = None) -> List[Tuple[str, float]]:
    """Return a list of contract awards (name, value in billions USD).

    Args:
        segment: Business-segment name (e.g. ``"Ingalls"``).
        year: Optional fiscal year filter.  If ``None`` (default) data from all
            years are returned.
    Returns:
        A list where each element is ``(contract_name, award_value_billion)``.
    """

    return list_contract_awards(segment, year)


@_make_tool
def get_total_award_value_tool(segment: str, year: Optional[int] = None) -> float:
    """Aggregate value of contract awards for *segment* (in billions USD).

    Args:
        segment: Business-segment name.
        year: Optional fiscal year filter.  If ``None`` (default) the total is
            computed across all available years.
    Returns:
        The total award value expressed **in billions of USD**.
    """

    return get_total_award_value(segment, year)

###############################################################################
#                               Public export                                 #
###############################################################################

TOOLS = [
    list_all_segments_tool,
    list_metrics_for_segment_tool,
    get_available_years_for_metric_tool,
    get_metric_value_tool,
    calculate_growth_rate_tool,
    list_contract_awards_tool,  # distractor
    get_total_award_value_tool,  # distractor
]
