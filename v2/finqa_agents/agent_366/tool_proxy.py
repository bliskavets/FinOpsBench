from __future__ import annotations

"""Expose the public helpers defined in tools_augmented.py as *smolagents* tools.

The agent_runner.py script imports the variable ``TOOLS`` from this module and
feeds it to a *smolagents* ``ToolCallingAgent``.  Consequently, every function
listed inside ``TOOLS`` **must** already be decorated with
``smolagents.tools.tool`` so that the framework recognises them as callable
tools.
"""

from typing import List

from tools_augmented import (
    list_available_years,
    get_year_id,
    get_category_id,
    get_benefit_amount_by_ids,
    calculate_percent_growth,
    get_other_financial_metric,
    list_other_metrics,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Primary tools – these are required to solve the target question
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every calendar year present in the synthetic finance database.

    Returns:
        A list like ``[2010, 2011, 2012, ...]`` in ascending order.
    """

    return list_available_years()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a *calendar* ``year`` (e.g. 2012) into its internal DB id.

    Args:
        year: Four–digit calendar year.
    Returns:
        Surrogate primary-key value used in the database for the provided year.
    """

    return get_year_id(year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal id that corresponds to a benefit category name.

    Example category names include ``"benefit payments"`` or
    ``"net benefit payments"``.

    Args:
        category_name: Exact text of the benefit category.
    Returns:
        Surrogate id for the given category.
    """

    return get_category_id(category_name)


@_make_tool
def get_benefit_amount_by_ids_tool(year_id: int, category_id: int) -> float:
    """Fetch the amount (in *thousands* of USD) for the specified IDs.

    Args:
        year_id: Value obtained via ``get_year_id_tool``.
        category_id: Value obtained via ``get_category_id_tool``.
    Returns:
        Numeric amount stored in the disclosure table (thousands of USD).
    """

    return get_benefit_amount_by_ids(year_id, category_id)


@_make_tool
def calculate_percent_growth_tool(start_value: float, end_value: float) -> float:
    """Compute percentage growth between ``start_value`` and ``end_value``.

    The result is rounded to two decimal places – for example,
    ``calculate_percent_growth_tool(100.0, 112.6)`` returns ``12.6``.

    Args:
        start_value: Initial numeric value.
        end_value:   Subsequent numeric value.
    Returns:
        Percentage growth, rounded to two decimals.
    """

    return calculate_percent_growth(start_value, end_value)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal answer
###############################################################################

@_make_tool
def get_other_financial_metric_tool(year: int, metric: str) -> float:
    """Return a miscellaneous (non-benefit) financial metric from the DB.

    Args:
        year:   Calendar year (e.g., 2013).
        metric: Metric name such as ``"total_assets"``.
    Returns:
        The requested amount as a float.
    """

    return get_other_financial_metric(year, metric)


@_make_tool
def list_other_metrics_tool() -> List[str]:
    """List all metric names available in the *other_financials* table."""

    return list_other_metrics()

###############################################################################
# Aggregate them in the order we wish to expose to the agent
###############################################################################

TOOLS = [
    list_available_years_tool,
    get_year_id_tool,
    get_category_id_tool,
    get_benefit_amount_by_ids_tool,
    calculate_percent_growth_tool,
    # distraction helpers
    get_other_financial_metric_tool,
    list_other_metrics_tool,
]
