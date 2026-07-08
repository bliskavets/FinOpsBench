from __future__ import annotations

"""tool_proxy.py
A thin wrapper that exposes the helper functions found in *tools_augmented.py*
as first-class *smolagents* tools.  The agent_runner.py script imports the
``TOOLS`` list defined at the bottom of this file and wires it into a
``ToolCallingAgent``.

Every function wrapped with ``@_make_tool`` **must** have a Google-style
docstring that explicitly documents *all* parameters – otherwise
*smolagents* is unable to auto-generate a JSON schema and will raise an
exception.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_metrics,
    list_years_for_metric,
    fetch_quarterly_metric,
    sum_quarters,
    fetch_single_quarter_metric,
    get_metric_friendly_name,
    list_metrics_with_friendly_names,
)

###############################################################################
# Core tools – typically required for the CapEx-average task
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric *codes* present in the finance database.

    Args:
        None

    Returns:
        List[str]: A list such as ``["CAPEX", "OPEX"]`` enumerating every
        distinct metric code stored in the ``quarterly_financials`` table.
    """
    return list_available_metrics()


@_make_tool
def list_years_for_metric_tool(metric_code: str) -> List[int]:
    """List every fiscal year that contains at least one quarterly entry for *metric_code*.

    Args:
        metric_code (str): Canonical metric code (e.g. ``"CAPEX"``).  The
            lookup is case-insensitive.

    Returns:
        List[int]: Sorted list of fiscal years for which *any* data exists for
        the specified metric.
    """
    return list_years_for_metric(metric_code)


@_make_tool
def fetch_quarterly_metric_tool(year: int, metric_code: str) -> List[float]:
    """Retrieve the four quarterly amounts (in millions) for *metric_code* in *year*.

    Args:
        year (int): Fiscal year of interest (e.g. ``2013``).
        metric_code (str): Metric code such as ``"CAPEX"``.

    Returns:
        List[float]: A length-4 list ordered Q1–Q4 containing the quarterly
        values in millions.  Raises a ``ValueError`` if no data is found.
    """
    return fetch_quarterly_metric(year, metric_code)


@_make_tool
def sum_quarters_tool(values: List[float]) -> float:
    """Return the sum of the supplied numeric values.

    Args:
        values (List[float]): Collection of quarterly numbers in millions.

    Returns:
        float: The arithmetic sum of the items in *values*.
    """
    return sum_quarters(values)

###############################################################################
# Supplementary / distraction tools – included for parity with tools_augmented
###############################################################################


@_make_tool
def fetch_single_quarter_metric_tool(year: int, quarter: int, metric_code: str) -> float:
    """Fetch the amount for a single quarter of the given metric.

    Args:
        year (int): Fiscal year, e.g. ``2012``.
        quarter (int): Quarter number (1–4).
        metric_code (str): Metric code such as ``"CAPEX"``.

    Returns:
        float: The requested quarter's value in millions.
    """
    return fetch_single_quarter_metric(year, quarter, metric_code)


@_make_tool
def get_metric_friendly_name_tool(metric_code: str) -> str:
    """Translate an internal metric code to a human-readable name.

    Args:
        metric_code (str): Metric code, e.g. ``"CAPEX"``.

    Returns:
        str: The friendly display name such as ``"Capital Expenditures"``.
    """
    return get_metric_friendly_name(metric_code)


@_make_tool
def list_metrics_with_friendly_names_tool() -> List[Tuple[str, str]]:
    """Return every metric code together with its friendly name.

    Args:
        None

    Returns:
        List[Tuple[str, str]]: A list like ``[("CAPEX", "Capital Expenditures"), …]``.
    """
    return list_metrics_with_friendly_names()

###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    list_years_for_metric_tool,
    fetch_quarterly_metric_tool,
    sum_quarters_tool,
    fetch_single_quarter_metric_tool,
    get_metric_friendly_name_tool,
    list_metrics_with_friendly_names_tool,
]
