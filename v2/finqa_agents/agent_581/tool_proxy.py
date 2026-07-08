from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the **exact same public helpers** contained in
`tools_augmented.py` as *smolagents*-compatible tools so that
`agent_runner.py` can import them via the `TOOLS` list.

Nothing about the core business logic is re-implemented here – we simply wrap
(and document) each underlying helper with the `@_make_tool` decorator from
`smolagents.tools`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_report_types,
    get_report_id,
    get_metric_by_report,
    get_metric_first_report,
    calculate_ratio,
    format_percentage,
)

###############################################################################
# Thin wrappers around the real helper functions
###############################################################################


@_make_tool
def list_available_report_types_tool(year: int) -> List[str]:
    """Return all distinct report types stored for the specified fiscal year.

    Args:
        year (int): Fiscal year (e.g., ``2015``).

    Returns:
        List[str]: Report-type strings such as ``["audited", "proforma"]``.
    """
    return list_available_report_types(year)


@_make_tool
def get_report_id_tool(year: int, report_type: str) -> int:
    """Return the internal ``report_id`` for a given (year, report_type) pair.

    Args:
        year (int): Fiscal year (e.g., ``2015``).
        report_type (str): Variant name (e.g., ``"proforma"``).

    Returns:
        int: Primary-key identifier for the requested report.
    """
    return get_report_id(year, report_type)


@_make_tool
def get_metric_by_report_tool(report_id: int, metric_name: str) -> float:
    """Fetch a specific metric value for the supplied ``report_id``.

    Args:
        report_id (int): Identifier obtained via ``get_report_id_tool``.
        metric_name (str): Metric to retrieve (e.g., ``"net_sales"``).

    Returns:
        float: Numeric metric value.
    """
    return get_metric_by_report(report_id, metric_name)


@_make_tool
def get_metric_first_report_tool(year: int, metric_name: str) -> float:
    """Convenience helper that reads *metric_name* from the earliest report of *year*.

    This is included mainly as a distraction – it may not correspond to the
    ground-truth pro-forma figures.

    Args:
        year (int): Fiscal year.
        metric_name (str): Metric name.

    Returns:
        float: Metric value from the first report stored for the year.
    """
    return get_metric_first_report(year, metric_name)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Return ``numerator / denominator``.

    Args:
        numerator (float): Value to divide.
        denominator (float): Value to divide by (must be non-zero).

    Returns:
        float: The calculated ratio.
    """
    return calculate_ratio(numerator, denominator)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with the given precision.

    Args:
        value (float): Ratio expressed as a pure number (e.g., ``0.078``).
        decimals (int, optional): Number of decimal places. Defaults to ``1``.

    Returns:
        str: Human-readable percentage, e.g. ``"7.8%"``.
    """
    return format_percentage(value, decimals)


###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    list_available_report_types_tool,
    get_report_id_tool,
    get_metric_by_report_tool,
    get_metric_first_report_tool,
    calculate_ratio_tool,
    format_percentage_tool,
]
