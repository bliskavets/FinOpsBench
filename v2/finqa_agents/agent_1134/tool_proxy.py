from __future__ import annotations

"""tool_proxy.py
This module exposes the business-logic helpers defined in *tools_augmented.py*
as *smolagents*-compatible **tools**.  The :pyfile:`agent_runner.py` script
imports the ``TOOLS`` list from here and feeds it to a
:class:`smolagents.ToolCallingAgent`.

Each wrapper function:
1. Simply forwards the call to the underlying helper; **no extra logic**.
2. Provides a docstring that fully documents *every* argument so that
   ``smolagents`` can derive a JSON schema without errors.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_metric_value,
    get_metric_value_by_name,
    calculate_difference,
    list_available_metrics,
    list_company_years,
)

###############################################################################
# smolagents-compatible wrapper functions                                     #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D400,D401
    """Return the internal numeric *company_id* for a company.

    Args:
        company_name: Exact name of the company (e.g. ``"TargetCorp"``).

    Returns:
        Surrogate integer primary-key identifying the company.
    """

    return get_company_id(company_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D400,D401
    """Return the internal numeric *metric_id* for a financial metric.

    Args:
        metric_name: Human-readable metric name (e.g. ``"Gross Margin Percentage"``).

    Returns:
        Surrogate integer primary-key identifying the metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_metric_value_tool(company_id: int, year: int, metric_id: int) -> float:  # noqa: D400,D401
    """Fetch the stored value for a (company, year, metric) triple.

    Args:
        company_id: Primary-key of the company.
        year: Fiscal year (e.g. ``2012``).
        metric_id: Primary-key of the metric.

    Returns:
        Numeric value as ``float``.
    """

    return get_metric_value(company_id, year, metric_id)


@_make_tool
def get_metric_value_by_name_tool(company_name: str, year: int, metric_name: str) -> float:  # noqa: D400,D401
    """Convenience wrapper that retrieves a metric using *names*.

    Args:
        company_name: Exact name of the company (e.g. ``"TargetCorp"``).
        year: Fiscal year (e.g. ``2012``).
        metric_name: Human-readable metric name (e.g. ``"Gross Margin Percentage"``).

    Returns:
        Numeric value as ``float``.
    """

    return get_metric_value_by_name(company_name, year, metric_name)


@_make_tool
def calculate_difference_tool(later_value: float, earlier_value: float) -> float:  # noqa: D400,D401
    """Compute ``later_value − earlier_value`` rounded to one decimal place.

    Args:
        later_value: Value for the more-recent period (numerator in the subtraction).
        earlier_value: Value for the earlier period (subtrahend in the subtraction).

    Returns:
        Difference rounded to one decimal place.
    """

    return calculate_difference(later_value, earlier_value)


# ---------------------------------------------------------------------------
# Optional / decoy helpers                                                    
# ---------------------------------------------------------------------------

@_make_tool
def list_available_metrics_tool() -> List[str]:  # noqa: D400,D401
    """Return an alphabetically-sorted list of all metric names present in the DB.

    This helper is a *decoy*; it is **not** required for the optimal solution
    but is provided to increase the search space for the agent.

    Args:
    Returns:
        List of metric names as strings.
    """

    return list_available_metrics()


@_make_tool
def list_company_years_tool(company_name: str) -> List[int]:  # noqa: D400,D401
    """List fiscal years for which any data exist for the specified company.

    Args:
        company_name: Exact company name (e.g. ``"TargetCorp"``).

    Returns:
        Sorted list of fiscal years (integers).
    """

    return list_company_years(company_name)


###############################################################################
# Public tool collection consumed by *agent_runner.py*                        #
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_metric_id_tool,
    get_metric_value_tool,
    get_metric_value_by_name_tool,
    calculate_difference_tool,
    list_available_metrics_tool,  # decoy
    list_company_years_tool,      # decoy
]
