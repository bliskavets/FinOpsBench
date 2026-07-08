from __future__ import annotations

"""tool_proxy.py

Light-weight wrappers that expose the business-domain functions contained in
*tools_augmented.py* to a HuggingFace **smolagents** ToolCallingAgent.  Each
wrapper is decorated with `@_make_tool`, thereby turning the underlying Python
function into a *Tool* object that the agent can invoke via function-calling.

The set of exported tools mirrors – one-for-one – the public helpers in
*tools_augmented.py* and therefore matches exactly what the agent’s system
prompt advertises:
    • list_fiscal_years
    • list_divisions
    • get_division_status
    • get_cash_flow
    • aggregate_cash_flow
    • compute_average
    • list_metrics        (distractor)
    • get_metric_value    (distractor)
"""

from typing import List

# ---------------------------------------------------------------------------
# Import underlying business logic and the smolagents decorator
# ---------------------------------------------------------------------------

import tools_augmented as _biz
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – actually useful for solving the cash-flow question
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the finance system.

    Returns:
        List[int]: Fiscal years in ascending order.
    """
    return _biz.list_fiscal_years()


@_make_tool
def list_divisions_tool(active_only: bool = True) -> List[str]:
    """Return the names of business divisions.

    Args:
        active_only (bool, optional): If *True* (default) only divisions whose
            status is ``"active"`` are returned.  If *False* inactive divisions
            are included as well.

    Returns:
        List[str]: The requested division names.
    """
    return _biz.list_divisions(active_only=active_only)


@_make_tool
def get_division_status_tool(division_name: str) -> str:
    """Return the *status* of a division (e.g. ``"active"``).

    Args:
        division_name (str): Exact name of the division.

    Returns:
        str: Status label of the division.
    """
    return _biz.get_division_status(division_name)


@_make_tool
def get_cash_flow_tool(year: int, division_name: str) -> float:
    """Return the cash-flow amount for a single division in a given year.

    Args:
        year (int): Fiscal year (e.g. 2012).
        division_name (str): Name of the division.

    Returns:
        float: Cash-flow expressed in **millions** of USD.
    """
    return _biz.get_cash_flow(year, division_name)


@_make_tool
def aggregate_cash_flow_tool(year: int, include_inactive: bool = False) -> float:
    """Return *total* cash-flow across divisions for a fiscal year.

    Args:
        year (int): Fiscal year of interest.
        include_inactive (bool, optional): If *True* inactive divisions are
            included in the total; default is *False*.

    Returns:
        float: Consolidated cash-flow (millions USD).
    """
    return _biz.aggregate_cash_flow(year, include_inactive=include_inactive)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values (List[float]): A non-empty list of numeric values.

    Returns:
        float: The average of the supplied numbers.
    """
    return _biz.compute_average(values)

###############################################################################
# Distractor / supplementary tools – not required for optimal reasoning
###############################################################################

@_make_tool
def list_metrics_tool() -> List[str]:
    """Return available corporate-level metric names (distractor).

    Returns:
        List[str]: Metric names such as ``"net_sales"``.
    """
    return _biz.list_metrics()


@_make_tool
def get_metric_value_tool(year: int, metric_name: str) -> float:
    """Return the value of a metric for a given year (distractor).

    Args:
        year (int): Fiscal year.
        metric_name (str): Name of the metric, exactly as given by
            :func:`list_metrics_tool`.

    Returns:
        float: Metric amount (millions USD).
    """
    return _biz.get_metric_value(year, metric_name)

# ---------------------------------------------------------------------------
# Public list of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_fiscal_years_tool,
    list_divisions_tool,
    get_division_status_tool,
    get_cash_flow_tool,
    aggregate_cash_flow_tool,
    compute_average_tool,
    list_metrics_tool,      # distractor
    get_metric_value_tool,  # distractor
]
