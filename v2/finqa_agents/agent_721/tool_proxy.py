"""tool_proxy.py

Expose the same augmented-finance helper functions as *smolagents* tools so
that `agent_runner.py` can wire them into a ToolCallingAgent.
"""
from __future__ import annotations

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# Low-level helpers that actually talk to the SQLite DB ----------------------
from tools_augmented import (
    list_companies_by_sector,
    list_report_dates,
    get_metric_value,
    get_first_report_date_in_year,
    get_quarterly_dividends,
)

###############################################################################
# Tool wrappers – the @_make_tool decorator turns plain callables into
# *smolagents* Tool objects with automatically derived JSON-schemas.
###############################################################################


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:  # type: ignore[valid-type]
    """Return all company names that belong to *sector*.

    Args:
        sector: The sector to search within (e.g., "Semiconductors").
    Returns:
        A list of company names in the requested sector.
    """

    return list_companies_by_sector(sector)


@_make_tool
def list_report_dates_tool(  # type: ignore[valid-type]
    company_name: str,
    metric_type: str = "cumulative_total_return",
) -> List[str]:
    """Return every report date for *company_name* that contains *metric_type*.

    Args:
        company_name: Exact company name as stored in the DB.
        metric_type: Metric type to filter for (default ``"cumulative_total_return"``).
    Returns:
        ISO date strings (YYYY-MM-DD) sorted ascending.
    """

    return list_report_dates(company_name, metric_type)


@_make_tool
def get_metric_value_tool(  # type: ignore[valid-type]
    company_name: str,
    report_date: str,
    metric_type: str = "cumulative_total_return",
) -> Optional[float]:
    """Return the numeric value of *metric_type* for *company_name* on *report_date*.

    Args:
        company_name: Company whose metric is requested.
        report_date: ISO date string (YYYY-MM-DD).
        metric_type: Metric to retrieve (default ``"cumulative_total_return"``).
    Returns:
        The metric value, or ``None`` if not present.
    """

    return get_metric_value(company_name, report_date, metric_type)


@_make_tool
def get_first_report_date_in_year_tool(  # type: ignore[valid-type]
    company_name: str,
    year: int,
    metric_type: str = "cumulative_total_return",
) -> Optional[str]:
    """Return the earliest report date in *year* with *metric_type* for *company_name*.

    Args:
        company_name: Exact company name.
        year: Calendar year (e.g., 2012).
        metric_type: Metric type to filter for.
    Returns:
        ISO date string of the first matching report, or ``None`` if none exists.
    """

    return get_first_report_date_in_year(company_name, year, metric_type)


@_make_tool
def get_quarterly_dividends_tool(  # type: ignore[valid-type]
    company_name: str,
    start_year: int,
    end_year: int,
) -> List[float]:
    """Return per-share dividends declared between *start_year* and *end_year* (inclusive).

    Args:
        company_name: Exact company name.
        start_year: Earliest fiscal year (inclusive).
        end_year: Latest fiscal year (inclusive).
    Returns:
        A list of dividend amounts ordered by ex-dividend date.
    """

    return get_quarterly_dividends(company_name, start_year, end_year)


###############################################################################
# Public export expected by `agent_runner.py`
###############################################################################

TOOLS = [
    list_companies_by_sector_tool,
    list_report_dates_tool,
    get_metric_value_tool,
    get_first_report_date_in_year_tool,
    get_quarterly_dividends_tool,
]
