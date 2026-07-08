from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the functions that live in ``tools_augmented.py`` as *smolagents* tools.
The ``agent_runner.py`` script will simply import the symbol ``TOOLS`` from
this module and feed it to ``ToolCallingAgent``.

A *smolagents* tool must:
1.  Be a normal Python ``callable``.
2.  Be decorated with ``@smolagents.tools.tool`` so that its signature and
    docstring can be turned into a JSON-schema that the LLM understands.
3.  Contain a docstring with **fully-specified** ``Args:`` / ``Returns:``
    sections – otherwise the decorator will raise an exception.  (This was the
    root-cause of the previous crash.)

The wrappers below satisfy those requirements while delegating the real work
straight to the original helper inside *tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level helpers that actually touch the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_report_date_id,
    get_metric_value,
    calculate_percentage_change,
    list_company_tickers,
    list_metrics,
    list_report_dates,
    compute_average_metric,
    list_companies_with_metric,
)

###############################################################################
# One thin wrapper per underlying function – rich docstrings are mandatory ▶️
###############################################################################

@_make_tool
def get_company_id_tool(ticker: str) -> int:  # noqa: D401 – simple helper
    """Return the internal numeric identifier for a company ticker.

    Args:
        ticker: Public stock-ticker symbol (e.g. "HUM").  Case-insensitive.

    Returns:
        The database-wide *company_id* that corresponds to ``ticker``.
    """
    return get_company_id(ticker)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal identifier for a metric such as "TOTAL_RETURN".

    Args:
        metric_name: Human-readable name of the metric (case-insensitive).

    Returns:
        Numeric *metric_id* used internally by the database engine.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_report_date_id_tool(date_str: str) -> int:
    """Return the internal identifier for a report date like "12/31/2012".

    Args:
        date_str: Calendar date in the format ``MM/DD/YYYY``.

    Returns:
        Numeric *date_id* that refers to ``date_str`` inside the database.
    """
    return get_report_date_id(date_str)


@_make_tool
def get_metric_value_tool(company_id: int, metric_name: str, date_str: str) -> float:
    """Fetch a metric value for a company on a specific date.

    Args:
        company_id: The identifier obtained via :pyfunc:`get_company_id_tool`.
        metric_name: Metric name such as "TOTAL_RETURN".
        date_str: Date string in the format ``MM/DD/YYYY``.

    Returns:
        The numeric value stored for the triple *(company_id, metric_name, date_str)*.
    """
    return get_metric_value(company_id, metric_name, date_str)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percent change from one numeric value to another.

    Args:
        start_value: Initial value (denominator in the %-change formula).
        end_value:   Final value (numerator in the %-change formula).

    Returns:
        Percent change computed as ``(end_value − start_value) / start_value × 100``.
        A *negative* result indicates a decline.
    """
    return calculate_percentage_change(start_value, end_value)


@_make_tool
def list_company_tickers_tool() -> List[str]:
    """Return all company ticker symbols stored in the database.

    Args:
        None

    Returns:
        A list of ticker strings (e.g. ["AET", "CVS", "HUM", ...]).
    """
    return list_company_tickers()


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return every metric name that exists in the database.

    Args:
        None

    Returns:
        A list of metric names (strings).
    """
    return list_metrics()


@_make_tool
def list_report_dates_tool() -> List[str]:
    """Return all report dates in chronological order.

    Args:
        None

    Returns:
        A list of date strings in the ``MM/DD/YYYY`` format.
    """
    return list_report_dates()


@_make_tool
def compute_average_metric_tool(company_ticker: str, metric_name: str) -> float:
    """Compute the arithmetic mean of a metric for a given company.

    Args:
        company_ticker: Stock-ticker symbol (e.g. "HUM").
        metric_name:    Name of the metric whose average should be calculated.

    Returns:
        The average (mean) of all stored values for the specified
        *(company_ticker, metric_name)* pair.
    """
    return compute_average_metric(company_ticker, metric_name)


@_make_tool
def list_companies_with_metric_tool(metric_name: str) -> List[str]:
    """List all tickers that have at least one entry for the given metric.

    Args:
        metric_name: Name of the metric (e.g. "MARKET_CAP").

    Returns:
        A list of ticker symbols for companies that possess the metric.
    """
    return list_companies_with_metric(metric_name)


###############################################################################
# Aggregate every wrapped callable into the export that *agent_runner.py* uses
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_metric_id_tool,
    get_report_date_id_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    list_company_tickers_tool,
    list_metrics_tool,
    list_report_dates_tool,
    compute_average_metric_tool,
    list_companies_with_metric_tool,
]
