from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helpers from *tools_augmented.py* as
`smolagents`-compatible tools so that **agent_runner.py** can import and use
them.

The file mirrors the wrappers defined in *agent.py* but keeps the dependency
surface minimal: it only re-exports the tools in a TOOLS list that the
runner expects.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_company_segments,
    list_years_for_company_segment,
    list_available_metrics,
    get_segment_metric_amount,
    describe_metric,
    get_company_wide_metric_amount,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the list of company names present in the synthetic database."""

    return list_companies()


@_make_tool
def list_company_segments_tool(company: str) -> List[str]:
    """List the *segment names* that belong to a company.

    Args:
        company: Company name (case-insensitive match is accepted).

    Returns:
        Alphabetically-sorted segment names belonging to *company*.
    """

    return list_company_segments(company)


@_make_tool
def list_years_for_company_segment_tool(company: str, segment: str) -> List[int]:
    """Return fiscal years that contain data for a (company, segment) pair.

    Args:
        company: Company name.
        segment: Segment name that belongs to *company*.

    Returns:
        Sorted list of fiscal years available for the requested key.
    """

    return list_years_for_company_segment(company, segment)


@_make_tool
def list_available_metrics_tool(company: str, segment: str, year: int) -> List[str]:
    """List metric names recorded for *company / segment / year*.

    Args:
        company: Company name.
        segment: Segment name.
        year: Fiscal year of interest.

    Returns:
        Alphabetically-sorted metric names.
    """

    return list_available_metrics(company, segment, year)


@_make_tool
def get_segment_metric_amount_tool(company: str, segment: str, year: int, metric: str) -> float:
    """Fetch the numeric amount (in millions USD) for a metric.

    Args:
        company: Company name.
        segment: Segment name.
        year: Fiscal year.
        metric: Metric whose value you want to retrieve.

    Returns:
        Amount expressed in *millions* of USD.
    """

    return get_segment_metric_amount(company, segment, year, metric)


@_make_tool
def describe_metric_tool(metric: str) -> str:
    """Return a short textual description of *metric* (no numbers).

    Args:
        metric: Name of the metric to describe.

    Returns:
        Human-readable description of the requested metric.
    """

    return describe_metric(metric)


@_make_tool
def get_company_wide_metric_amount_tool(company: str, year: int, metric: str) -> float:
    """Return *metric* summed across **all segments** for *company* in *year*.

    Args:
        company: Company name.
        year: Fiscal year.
        metric: Metric whose company-wide value you want.

    Returns:
        Aggregated amount (in millions USD).
    """

    return get_company_wide_metric_amount(company, year, metric)


###############################################################################
#                               Public list                                   #
###############################################################################

TOOLS = [
    list_companies_tool,
    list_company_segments_tool,
    list_years_for_company_segment_tool,
    list_available_metrics_tool,
    get_segment_metric_amount_tool,
    describe_metric_tool,
    get_company_wide_metric_amount_tool,
]
