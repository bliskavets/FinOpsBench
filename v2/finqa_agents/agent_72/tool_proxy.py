from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the toolbox that *smolagents* will use when
executed via `agent_runner.py`.

Every public helper from tools_augmented.py is wrapped with the
`@smolagents.tools.tool` decorator so that the LLM can call it through
OpenAI function-calling.  All wrapped callables are collected into the
`TOOLS` list that `agent_runner.py` imports.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_segments,
    get_metric_value,
    get_operating_profit,
    compute_growth_rate,
    get_net_sales,
    get_research_expense,
    get_metric_time_series,
)

###############################################################################
# Core tools – essential for answering the target question                    #
###############################################################################


@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return a list of all business-segment **codes** present in the database.

    Args:
        None
    Returns:
        List[str]: Sorted list with segment codes, e.g. `["AER", "MFC", "MST"]`.
    """

    return list_available_segments()


@_make_tool
def get_metric_value_tool(segment_code: str, metric_name: str, year: int) -> float:
    """Fetch the numeric value of *metric_name* for *segment_code* in *year*.

    Args:
        segment_code (str): Abbreviation of the business segment (e.g. "MST").
        metric_name  (str): Metric name such as "operating_profit".
        year         (int): Fiscal year to query (e.g. `2012`).

    Returns:
        float: Requested metric value expressed in millions of USD (as stored).
    """

    return get_metric_value(segment_code, metric_name, year)


@_make_tool
def get_operating_profit_tool(segment_code: str, year: int) -> float:
    """Return the *operating profit* for a given segment and fiscal year.

    Args:
        segment_code (str): Business-segment code (e.g. "MST").
        year         (int): Fiscal year (e.g. `2012`).

    Returns:
        float: Operating-profit figure in millions of USD.
    """

    return get_operating_profit(segment_code, year)


@_make_tool
def compute_growth_rate_tool(current_value: float, previous_value: float) -> str:
    """Compute the year-over-year growth rate between two numeric values.

    Args:
        current_value  (float): Value for the *current* period (numerator).
        previous_value (float): Value for the *previous* period (denominator).

    Returns:
        str: Growth rate formatted with one decimal place followed by "%".
              Example – `"14.3%"`.
    """

    return compute_growth_rate(current_value, previous_value)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_net_sales_tool(segment_code: str, year: int) -> float:
    """Return *net sales* for the given segment and year (distractor).

    Args:
        segment_code (str): Business-segment code.
        year         (int): Fiscal year.

    Returns:
        float: Net-sales amount in millions of USD.
    """

    return get_net_sales(segment_code, year)


@_make_tool
def get_research_expense_tool(segment_code: str, year: int) -> float:
    """Return research & development expense – not needed for the main task.

    Args:
        segment_code (str): Business-segment code.
        year         (int): Fiscal year.

    Returns:
        float: R&D expense in millions of USD.
    """

    return get_research_expense(segment_code, year)


@_make_tool
def get_metric_time_series_tool(segment_code: str, metric_name: str) -> Dict[int, float]:
    """Return a complete time-series (year → value) for *metric_name*.

    Args:
        segment_code (str): Business-segment code.
        metric_name  (str): Metric of interest, e.g. "backlog_year_end".

    Returns:
        Dict[int, float]: Mapping where keys are years and values are the
        corresponding metric values (in millions of USD).
    """

    return get_metric_time_series(segment_code, metric_name)

###############################################################################
# Aggregate the tools into the list expected by agent_runner.py               #
###############################################################################

TOOLS = [
    list_available_segments_tool,
    get_metric_value_tool,
    get_operating_profit_tool,
    compute_growth_rate_tool,
    get_net_sales_tool,          # distractor
    get_research_expense_tool,   # distractor
    get_metric_time_series_tool, # distractor
]
