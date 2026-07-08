from __future__ import annotations

"""tool_proxy.py

This module exposes the *exact* set of callable tools that the LLM agent will
be allowed to use when running via `agent_runner.py`.  Each wrapper is created
with `@smolagents.tools.tool` so that it becomes a *Tool* object compatible
with the **smolagents** framework.

The underlying business logic lives in *tools_augmented.py*; here we merely
forward the calls while adding rich doc-strings required by *smolagents*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_companies_by_keyword,
    list_metric_types,
    list_measurement_dates,
    get_metric_value,
    calculate_difference,
    calculate_percentage_return,
)

###############################################################################
# Wrapper functions passed to smolagents
###############################################################################


@_make_tool
def find_companies_by_keyword_tool(keyword: str) -> List[str]:
    """Return company or index names that *contain* the given keyword.

    Args:
        keyword: Sub-string to search for (case-insensitive).
    Returns:
        Alphabetically sorted list of matching names.
    """

    return find_companies_by_keyword(keyword)


@_make_tool
def list_metric_types_tool(company_name: str) -> List[str]:
    """List all metric types recorded for *company_name* (e.g., "cumulative_total").

    Args:
        company_name: Exact legal name of the company / index.
    Returns:
        List of metric-type strings.
    """

    return list_metric_types(company_name)


@_make_tool
def list_measurement_dates_tool(company_name: str, metric_type: str) -> List[str]:
    """Return every ISO date for which *company_name* has data for *metric_type*.

    Args:
        company_name: Exact company / index name.
        metric_type: Metric of interest (e.g., "cumulative_total").
    Returns:
        Chronologically sorted list of ISO date strings (YYYY-MM-DD).
    """

    return list_measurement_dates(company_name, metric_type)


@_make_tool
def get_metric_value_tool(company_name: str, metric_type: str, date_iso: str) -> float:
    """Fetch *metric_type* value for *company_name* on *date_iso*.

    Args:
        company_name: Exact company / index name.
        metric_type: Name of the metric (e.g., "cumulative_total").
        date_iso: Date in ISO format YYYY-MM-DD.
    Returns:
        Numeric value as a float.
    """

    return get_metric_value(company_name, metric_type, date_iso)


@_make_tool
def calculate_difference_tool(first_value: float, second_value: float) -> float:
    """Return *second_value − first_value*.

    Args:
        first_value: Starting numeric value.
        second_value: Ending numeric value.
    Returns:
        Arithmetic difference (float).
    """

    return calculate_difference(first_value, second_value)


@_make_tool
def calculate_percentage_return_tool(initial_value: float, final_value: float) -> float:
    """Return percentage change from *initial_value* to *final_value*.

    Args:
        initial_value: Starting numeric amount.
        final_value: Ending numeric amount.
    Returns:
        Percentage change expressed as a float (e.g., 12.3 for +12.3%).
    """

    return calculate_percentage_return(initial_value, final_value)

###############################################################################
# The list imported by agent_runner.py
###############################################################################

TOOLS = [
    find_companies_by_keyword_tool,
    list_metric_types_tool,
    list_measurement_dates_tool,
    get_metric_value_tool,
    calculate_difference_tool,
    calculate_percentage_return_tool,
]
