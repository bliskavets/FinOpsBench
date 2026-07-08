from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Public bridge between *tools_augmented.py* and the *smolagents* runtime used
in `agent_runner.py`.  Each helper defined in *tools_augmented.py* is wrapped
with the `@tool` decorator from *smolagents* so that the LLM can invoke it via
function-calling.  The wrapped callables are collected in the `TOOLS` list
imported by `agent_runner.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific primitives (un-decorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_metrics_for_company,
    list_years_for_metric,
    fetch_metric_value,
    compute_percentage_change,
    average_metric,
)

# ---------------------------------------------------------------------------
# 🛠  Wrapper functions – one thin shim per primitive
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all companies contained in the
    SQLite finance database.

    Returns:
        List[str]: Company names.
    """
    return list_companies()


@_make_tool
def list_metrics_for_company_tool(company_name: str) -> List[str]:
    """Return the financial metrics that exist for *company_name*.

    Args:
        company_name (str): Exact name of the company whose metrics you want
            to enumerate.

    Returns:
        List[str]: Metric names associated with *company_name*.
    """
    return list_metrics_for_company(company_name)


@_make_tool
def list_years_for_metric_tool(company_name: str, metric_name: str) -> List[int]:
    """List fiscal years for which *metric_name* is available for *company_name*.

    Args:
        company_name (str): Target company.
        metric_name  (str): Metric of interest (e.g., "net_revenue").

    Returns:
        List[int]: Sorted list of fiscal years.
    """
    return list_years_for_metric(company_name, metric_name)


@_make_tool
def fetch_metric_value_tool(company_name: str, metric_name: str, year: int) -> float:
    """Fetch a single metric value (in millions USD) from the database.

    Args:
        company_name (str): Exact company name.
        metric_name  (str): Metric to retrieve.
        year         (int): Fiscal year (e.g., 2008).

    Returns:
        float: Metric value expressed in millions of US dollars.
    """
    return fetch_metric_value(company_name, metric_name, year)


@_make_tool
def compute_percentage_change_tool(previous: float, current: float, rounding: int = 1) -> str:
    """Compute the percentage change from *previous* ➜ *current*.

    Args:
        previous (float): Earlier value.
        current  (float): Later value.
        rounding (int, optional): Number of decimal places to include in the
            result (default: 1).

    Returns:
        str: Percentage change formatted like "2.4%".
    """
    return compute_percentage_change(previous, current, rounding)


@_make_tool
def average_metric_tool(company_name: str, metric_name: str) -> float:
    """Return the arithmetic mean of *metric_name* for *company_name* across all years.

    This tool is mostly a distraction and is *not* required for the optimal
    solution path, but is exposed to emulate a more realistic environment.

    Args:
        company_name (str): Target company.
        metric_name  (str): Metric for which you want the average.

    Returns:
        float: Average value in millions USD.
    """
    return average_metric(company_name, metric_name)


# ---------------------------------------------------------------------------
# Registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_metrics_for_company_tool,
    list_years_for_metric_tool,
    fetch_metric_value_tool,
    compute_percentage_change_tool,
    average_metric_tool,
]
