from __future__ import annotations

"""tool_proxy.py

This module exposes the helpers implemented in ``tools_augmented.py`` as
proper *smolagents* tools so that they can be consumed by
``agent_runner.py``.  Each wrapper function contains a full Google-style
(or numpydoc-style) docstring with *Args* and *Returns* sections – this is
required for `smolagents.tools.tool` to auto-generate the JSON schema that
backs the tool-calling interface.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (NOT decorated – we wrap them below)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_net_cash_from_operations as _get_net_cash_from_operations,
    get_additions_to_properties as _get_additions_to_properties,
    get_total_debt as _get_total_debt,
    get_capital_expenditures as _get_capital_expenditures,
    calculate_difference as _calculate_difference,
    calculate_percentage as _calculate_percentage,
    get_calculated_cash_flow as _get_calculated_cash_flow,
    average_metric_across_years as _average_metric_across_years,
    is_metric_above_threshold as _is_metric_above_threshold,
)

###############################################################################
# Wrapper helpers – each turned into a smolagents Tool via @_make_tool
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of fiscal years present in the database.

    Args:
        None
    Returns:
        List[int]: Fiscal years for which *any* cash metrics exist, e.g.
        ``[2010, 2011, 2012, 2013]``.
    """

    return _list_available_years()


@_make_tool
def get_net_cash_from_operations_tool(year: int) -> Optional[float]:
    """Retrieve *net cash provided by operating activities* for a year.

    Args:
        year (int): Fiscal year of interest (e.g., ``2013``).

    Returns:
        Optional[float]: Amount in **millions of USD**, or ``None`` if the
        value is missing from the database.
    """

    return _get_net_cash_from_operations(year)


@_make_tool
def get_additions_to_properties_tool(year: int) -> Optional[float]:
    """Retrieve *additions to properties* for a fiscal year.

    Args:
        year (int): Fiscal year (e.g., ``2013``).

    Returns:
        Optional[float]: Amount in millions USD, or ``None`` if unavailable.
    """

    return _get_additions_to_properties(year)


@_make_tool
def get_total_debt_tool(year: int) -> Optional[float]:
    """Return the *total debt* reported for the specified year.

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Total debt in millions USD, or ``None`` if absent.
    """

    return _get_total_debt(year)


@_make_tool
def get_capital_expenditures_tool(year: int) -> Optional[float]:
    """Return *capital expenditures* for the given year (distractor metric).

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Capital expenditures in millions USD, or ``None`` if
        not recorded.
    """

    return _get_capital_expenditures(year)


@_make_tool
def calculate_difference_tool(minuend: float, subtrahend: float) -> float:
    """Return the arithmetic difference ``minuend − subtrahend``.

    Args:
        minuend (float): Value to subtract *from*.
        subtrahend (float): Value that will be subtracted.

    Returns:
        float: The resulting difference.
    """

    return _calculate_difference(minuend, subtrahend)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Format the ratio ``part / whole`` as a percentage string.

    Args:
        part (float): Numerator of the ratio.
        whole (float): Denominator of the ratio.
        precision (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Percentage string such as ``"64.75%"``.  If *whole* is 0 or
        ``None``, the function returns ``"N/A"``.
    """

    return _calculate_percentage(part, whole, precision)


@_make_tool
def get_calculated_cash_flow_tool(year: int) -> Optional[float]:
    """Compute the bespoke *cash flow* metric for the specified year.

    The scenario defines the metric as::

        cash flow = net cash from operations – additions to properties

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Cash-flow value in millions USD, or ``None`` if any
        underlying component is missing.
    """

    return _get_calculated_cash_flow(year)


@_make_tool
def average_metric_across_years_tool(metric: str) -> Optional[float]:
    """Return the *average* amount for a metric across all available years.

    Args:
        metric (str): Name of the metric (e.g., ``"total_debt"``).

    Returns:
        Optional[float]: The average amount, or ``None`` if the metric does
        not exist in the database.
    """

    return _average_metric_across_years(metric)


@_make_tool
def is_metric_above_threshold_tool(year: int, metric: str, threshold: float) -> bool:
    """Check whether a metric exceeds a numeric threshold for a given year.

    Args:
        year (int): Fiscal year.
        metric (str): Metric name (e.g., ``"total_debt"``).
        threshold (float): Threshold value with the same units as the metric.

    Returns:
        bool: ``True`` if the metric value is strictly greater than *threshold*;
        otherwise ``False``.
    """

    return _is_metric_above_threshold(year, metric, threshold)

###############################################################################
# The list that ``agent_runner.py`` imports
###############################################################################

TOOLS = [
    list_available_years_tool,
    get_net_cash_from_operations_tool,
    get_additions_to_properties_tool,
    calculate_difference_tool,
    calculate_percentage_tool,
    get_calculated_cash_flow_tool,
    average_metric_across_years_tool,
    is_metric_above_threshold_tool,
    get_total_debt_tool,          # distractor
    get_capital_expenditures_tool # distractor
]
