from __future__ import annotations
"""tool_proxy.py
-----------------------------------------------------------------------
Expose the helper functions in ``tools_augmented.py`` as *smol-agents*
compatible tools.  Each wrapper meets the documentation requirements
that *smol-agents* enforces when auto-generating a JSON schema: every
parameter appearing in the function signature is explicitly documented
under an ``Args:`` section.
-----------------------------------------------------------------------
"""

from typing import List

from smolagents.tools import tool as _make_tool

# --------------------------------------------------------------------
# Raw business-logic helpers -----------------------------------------
# --------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    search_metrics,
    get_metric_unit,
    get_metric_periods,
    get_values,
    calculate_average,
    get_quarterly_average,  # decoy – intentionally included
)

###############################################################################
# Wrapper functions – *fully* documented for smol-agents ----------------------
###############################################################################


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return **all** metric names stored in the finance database.

    Args:
    Returns:
        A list containing every metric identifier present in the company’s
        SQLite finance database.
    """
    return list_all_metrics()


@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Case-insensitive substring search over metric names.

    Args:
        keyword: Substring to look for inside each metric name.  Matching is
            carried out in a case-insensitive manner.

    Returns:
        A list of every metric name that contains the supplied *keyword*.
        The list can be empty if nothing matches.
    """
    return search_metrics(keyword)


@_make_tool
def get_metric_unit_tool(metric_name: str) -> str:
    """Return the unit of measure used for *metric_name*.

    Args:
        metric_name: Exact identifier of the metric (for example,
            ``"net_realized_capital_gains_after_tax"``).

    Returns:
        The unit string associated with the metric, e.g. "%" or
        "USD million".
    """
    return get_metric_unit(metric_name)


@_make_tool
def get_metric_periods_tool(metric_name: str) -> List[str]:
    """List the reporting period codes available for *metric_name*.

    Args:
        metric_name: Exact identifier of the metric whose period coverage is
            being queried.

    Returns:
        A list such as ``["FY", "Q1", "Q2", "Q3", "Q4"]`` indicating the
        period codes for which data exist.
    """
    return get_metric_periods(metric_name)


@_make_tool
def get_values_tool(metric_name: str, period_code: str, years_json: str) -> str:
    """Fetch numeric values for *metric_name* / *period_code* in given years.

    Args:
        metric_name: Exact name of the metric to query.
        period_code: Reporting period (e.g., ``"FY"``, ``"Q1"``).
        years_json: JSON-encoded list of fiscal years such as
            ``"[2002, 2003, 2004]"``.

    Returns:
        A JSON-encoded list of floats corresponding to the requested years, in
        the same order that the years were supplied.
    """
    return get_values(metric_name, period_code, years_json)


@_make_tool
def calculate_average_tool(numbers_json: str) -> float:
    """Compute the arithmetic mean of a JSON list of numbers.

    Args:
        numbers_json: JSON-encoded list of numeric values.

    Returns:
        The average of the numbers, rounded to one decimal place.
    """
    return calculate_average(numbers_json)


@_make_tool
def get_quarterly_average_tool(metric_name: str, year: int) -> float:
    """Return the average of Q1–Q4 values for *metric_name* in *year*.

    This helper is a **decoy tool** – it is *not* required for the optimal
    reasoning path, but is included to enlarge the search space and keep the
    environment realistic.

    Args:
        metric_name: Metric identifier to query.
        year: Fiscal year (e.g., ``2003``).

    Returns:
        The average of the four quarterly numbers for the specified metric and
        year, rounded to two decimal places.
    """
    return get_quarterly_average(metric_name, year)


# --------------------------------------------------------------------
# List of tool objects expected by ``agent_runner.py`` ----------------
# --------------------------------------------------------------------
TOOLS = [
    list_all_metrics_tool,
    search_metrics_tool,
    get_metric_unit_tool,
    get_metric_periods_tool,
    get_values_tool,
    calculate_average_tool,
    get_quarterly_average_tool,  # decoy
]
