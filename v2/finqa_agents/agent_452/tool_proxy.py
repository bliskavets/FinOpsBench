from __future__ import annotations

"""tool_proxy.py – bridge file that exposes the synthetic-environment helpers
as *smolagents* Tool objects so that **agent_runner.py** can import and use
them transparently.

The concrete business logic lives in *tools_augmented.py*; here we only wrap
those callables with the `@_make_tool` decorator and collect them into the
`TOOLS` list expected by `agent_runner.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_reporting_periods,
    list_award_categories,
    get_metric_value,
    calculate_annual_recognition,
    get_average_remaining_life_across_categories,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################


@_make_tool
def list_reporting_periods_tool() -> List[str]:
    """Return all reporting period end-dates available in the synthetic DB.

    Example return value: ["2015-12-31", "2016-12-31", "2017-12-31", ...]
    """

    return list_reporting_periods()


@_make_tool
def list_award_categories_tool() -> List[str]:
    """Return the list of equity-award category names tracked in the DB.

    Example return value: ["RSU_NONVESTED", "STOCK_OPTIONS", ...]
    """

    return list_award_categories()


@_make_tool
def get_metric_value_tool(period_end_date: str, category_name: str, metric_name: str) -> float:
    """Fetch a numeric metric for a given reporting period & award category.

    Args:
        period_end_date: Reporting period end-date in ISO format (e.g., "2017-12-31").
        category_name:   Award category (e.g., "RSU_NONVESTED").
        metric_name:     Metric to retrieve (e.g., "total_unrecognized_comp_cost").
    Returns:
        Metric value as a float.
    """

    return get_metric_value(period_end_date, category_name, metric_name)


@_make_tool
def calculate_annual_recognition_tool(total_unrecognized_million: float, remaining_life_years: float) -> float:
    """Compute the portion of cost expected to be recognised within one year.

    Straight-line allocation is assumed.

    Args:
        total_unrecognized_million: Total unrecognised cost in *millions* of USD.
        remaining_life_years:       Weighted-average remaining life in years.
    Returns:
        Amount (millions USD) expected to be recognised over a single year.
    """

    return calculate_annual_recognition(total_unrecognized_million, remaining_life_years)


@_make_tool
def get_average_remaining_life_across_categories_tool(period_end_date: str) -> float:
    """Return the average remaining life across *all* award categories for a period.

    Args:
        period_end_date: Reporting period end-date in ISO format.
    Returns:
        Simple average remaining life (years) across categories.
    """

    return get_average_remaining_life_across_categories(period_end_date)

###############################################################################
#                              Exported tool list                            #
###############################################################################

TOOLS = [
    list_reporting_periods_tool,
    list_award_categories_tool,
    get_metric_value_tool,
    calculate_annual_recognition_tool,
    get_average_remaining_life_across_categories_tool,
]
