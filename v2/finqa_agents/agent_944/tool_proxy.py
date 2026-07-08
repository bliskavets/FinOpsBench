from __future__ import annotations

"""tool_proxy.py – glue-layer exposing our DB helpers to *smolagents*

Each helper function from `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator.  The decorator needs well-formed
Google-style docstrings so that it can automatically derive a JSON schema
for every tool.  The previous version failed because some parameters were
not documented; this file fixes that issue.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_business_segments,
    get_segment_id,
    list_financial_metrics,
    get_metric_id,
    list_years_for_segment_metric,
    get_financial_value,
    get_companywide_metric,
    get_operating_profit,
    get_backlog,
)

# ---------------------------------------------------------------------------
# Wrapped helper-functions (each provided with a complete docstring)
# ---------------------------------------------------------------------------


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the *codes* of all business segments recorded in the database.

    Args:
        None

    Returns:
        A list of segment codes (e.g. ["AERO", "MFC", "RMS"]).
    """

    return list_business_segments()


@_make_tool
def get_segment_id_tool(segment_code: str) -> int:
    """Translate a business-segment *code* to its internal numeric id.

    Args:
        segment_code: Human-readable code such as "RMS", "MFC", "AERO".

    Returns:
        The integer primary-key id used for that segment inside the database.
    """

    return get_segment_id(segment_code)


@_make_tool
def list_financial_metrics_tool() -> List[str]:
    """Return the names of all financial metrics available in the database.

    Args:
        None

    Returns:
        A list of metric names (e.g. ["backlog", "net_sales", "operating_profit"]).
    """

    return list_financial_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric *name* (e.g. "net_sales") to its numeric id.

    Args:
        metric_name: The textual name of the metric to look up.

    Returns:
        The integer id of that metric in the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_segment_metric_tool(segment_code: str, metric_name: str) -> List[int]:
    """List calendar years for which data exists for *segment* & *metric*.

    Args:
        segment_code: Business-segment code, e.g. "RMS".
        metric_name:  Financial metric name, e.g. "net_sales".

    Returns:
        An ordered list of years (integers) for which a value is present.
    """

    return list_years_for_segment_metric(segment_code, metric_name)


@_make_tool
def get_financial_value_tool(segment_code: str, metric_name: str, year: int) -> int:
    """Fetch one numeric value (in millions USD) for (segment, metric, year).

    Args:
        segment_code: Business-segment code such as "RMS".
        metric_name:  Financial metric name, e.g. "net_sales".
        year:         Calendar year (four-digit integer).

    Returns:
        The value stored in the database, expressed in *millions* of USD.
    """

    return get_financial_value(segment_code, metric_name, year)


@_make_tool
def get_companywide_metric_tool(year: int, metric_name: str) -> int:
    """Return the company-wide total for *metric_name* in *year*.

    Args:
        year:         Calendar year to query.
        metric_name:  Metric whose company-wide total is desired.

    Returns:
        The sum of that metric across all segments (millions USD).
    """

    return get_companywide_metric(year, metric_name)


@_make_tool
def get_operating_profit_tool(segment_code: str, year: int) -> int:
    """Convenience wrapper to obtain operating profit for a segment & year.

    Args:
        segment_code: Business-segment code (e.g. "RMS").
        year:         Calendar year.

    Returns:
        Operating profit for that segment in the specified year (millions USD).
    """

    return get_operating_profit(segment_code, year)


@_make_tool
def get_backlog_tool(segment_code: str, year: int) -> int:
    """Return year-end backlog for the given segment and year.

    Args:
        segment_code: Business-segment code (e.g. "RMS").
        year:         Calendar year.

    Returns:
        Backlog value (in millions USD) stored in the database.
    """

    return get_backlog(segment_code, year)


# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_business_segments_tool,
    get_segment_id_tool,
    list_financial_metrics_tool,
    get_metric_id_tool,
    list_years_for_segment_metric_tool,
    get_financial_value_tool,
    get_companywide_metric_tool,
    get_operating_profit_tool,
    get_backlog_tool,
]