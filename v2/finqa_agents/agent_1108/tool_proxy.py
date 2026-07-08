from __future__ import annotations

"""Tool proxy exposing every helper from *tools_augmented.py* to a
HuggingFace *smolagents* ToolCallingAgent.  Each public function is wrapped
with the ``@_make_tool`` decorator **and** has a fully-specified Google-style
Docstring so that *smolagents* can auto-derive the JSON schema that is
required for structured tool calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the synthetic toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_available_metrics,
    get_year_id,
    get_metric_id,
    get_metric_description,
    get_metric_value,
    get_quarterly_values,
    calculate_percentage_decrease,
    fetch_metric_amount,
)

###############################################################################
# Thin wrappers – one per domain helper                                       #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the database (ascending order).

    Args:
    Returns:
        List[int]: Example – ``[2014, 2015, 2016, 2017]``.
    """

    return list_available_years()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the canonical names of all financial metrics stored in the DB.

    Args:
    Returns:
        List[str]: Example – ``["net_income", "net_revenue", "gross_margin"]``.
    """

    return list_available_metrics()


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Convert a fiscal year (e.g., 2017) into the internal database identifier.

    Args:
        fiscal_year (int): Four-digit fiscal year, e.g. ``2017``.
    Returns:
        int: Surrogate primary-key corresponding to *fiscal_year*.
    """

    return get_year_id(fiscal_year)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a metric name (e.g., "net_revenue") into the internal ID.

    Args:
        metric_name (str): Canonical metric name.
    Returns:
        int: Surrogate primary-key corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the human-readable description of a financial metric.

    Args:
        metric_name (str): Canonical metric name.
    Returns:
        str: Descriptive text stored in the database.
    """

    return get_metric_description(metric_name)


@_make_tool
def get_metric_value_tool(year_id: int, metric_id: int) -> float:
    """Retrieve the numeric amount for a given *(year_id, metric_id)* pair.

    Args:
        year_id (int): Surrogate key of the fiscal year.
        metric_id (int): Surrogate key of the metric.
    Returns:
        float: Monetary amount (in millions of USD).
    """

    return get_metric_value(year_id, metric_id)


@_make_tool
def get_quarterly_values_tool(year_id: int, metric_id: int) -> List[float]:
    """Return the four quarterly amounts for a given *(year_id, metric_id)* pair.

    Primarily a distraction – **not required** for the optimal reasoning path.

    Args:
        year_id (int): Surrogate key of the fiscal year.
        metric_id (int): Surrogate key of the metric.
    Returns:
        List[float]: Four floats representing Q1-Q4 values.
    """

    return get_quarterly_values(year_id, metric_id)


@_make_tool
def calculate_percentage_decrease_tool(old_value: float, new_value: float, decimals: int = 1) -> float:
    """Compute the percentage *decrease* from *old_value* to *new_value*.

    The result is rounded to *decimals* decimal places.

    Args:
        old_value (float): Starting numeric value.
        new_value (float): Ending numeric value.
        decimals (int, optional): Number of decimal places. Defaults to ``1``.
    Returns:
        float: Percentage decrease rounded to the requested precision.
    """

    return calculate_percentage_decrease(old_value, new_value, decimals)


@_make_tool
def fetch_metric_amount_tool(fiscal_year: int, metric_name: str) -> float:
    """Convenience wrapper that returns the amount for *(fiscal_year, metric_name)*.

    Args:
        fiscal_year (int): Four-digit fiscal year, e.g. ``2016``.
        metric_name (str): Canonical metric name, e.g. ``"net_revenue"``.
    Returns:
        float: Monetary amount (in millions of USD).
    """

    return fetch_metric_amount(fiscal_year, metric_name)


###############################################################################
# Public registry – imported by *agent_runner.py*                             #
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_available_metrics_tool,
    get_year_id_tool,
    get_metric_id_tool,
    get_metric_description_tool,
    get_metric_value_tool,
    get_quarterly_values_tool,
    calculate_percentage_decrease_tool,
    fetch_metric_amount_tool,
]
