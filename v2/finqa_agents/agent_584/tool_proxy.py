from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions found in *tools_augmented.py* as usable
*smolagents* tools.  Every wrapper below is decorated with
`@smolagents.tools.tool`, which auto-generates the JSON schema that
`smolagents` needs at run-time.

The most common source of runtime failures is an *incomplete* docstring –
`smolagents` parses docstrings to construct the OpenAI function-calling
schema and it **requires** that every argument appearing in the Python
signature is documented in an ``Args:`` section.  The first revision of
this file missed a few parameter descriptions and therefore crashed during
import.  All docstrings have now been expanded so that each argument is
properly explained.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_divisions,
    get_available_metrics,
    get_available_years_for_metric,
    get_metric_value,
    get_quarterly_sales,
    sum_quarterly_sales,
    compute_average,
    get_full_year_net_sales_via_quarters,
    get_mst_net_sales_legacy,
)

###############################################################################
# Wrapper functions (decorated so the agent can call them)                    #
###############################################################################


@_make_tool
def list_divisions_tool() -> List[str]:
    """Return the names of all business divisions stored in the database.

    Args:
    Returns:
        A list of division names sorted alphabetically (e.g. ``["Aeronautics", "MST", ...]``).
    """

    return list_divisions()


@_make_tool
def get_available_metrics_tool(division_name: str) -> List[str]:
    """List metric names recorded for a specific business division.

    Args:
        division_name: Name of the business unit (e.g. ``"MST"``).

    Returns:
        A list with the distinct metric names available for *division_name*
        (e.g. ``["net_sales", "operating_profit"]``).
    """

    return get_available_metrics(division_name)


@_make_tool
def get_available_years_for_metric_tool(division_name: str, metric_name: str) -> List[int]:
    """Return the fiscal years where *metric_name* exists for *division_name*.

    Args:
        division_name: Business unit identifier (e.g. ``"MST"``).
        metric_name:   Financial metric to query (e.g. ``"net_sales"``).

    Returns:
        Sorted list of integer years for which the specified metric is
        available (e.g. ``[2013, 2014, 2015]``).
    """

    return get_available_years_for_metric(division_name, metric_name)


@_make_tool
def get_metric_value_tool(division_name: str, year: int, metric_name: str) -> int:
    """Fetch the numeric value for (*division_name*, *year*, *metric_name*).

    Args:
        division_name: Business division name (e.g. ``"MST"``).
        year:          Fiscal year of interest (e.g. ``2015``).
        metric_name:   Name of the metric (e.g. ``"net_sales"``).

    Returns:
        The metric value as an integer (typically millions of USD).
    """

    return get_metric_value(division_name, year, metric_name)


@_make_tool
def get_quarterly_sales_tool(division_name: str, year: int) -> List[int]:
    """Return the four quarterly net-sales figures for a division/year.

    Args:
        division_name: Target business segment (e.g. ``"MST"``).
        year:          Fiscal year (e.g. ``2014``).

    Returns:
        A list of four integers representing sales for Q1–Q4, in millions.
    """

    return get_quarterly_sales(division_name, year)


@_make_tool
def sum_quarterly_sales_tool(values: List[int]) -> int:
    """Sum four quarterly values into a single full-year total.

    Args:
        values: A list containing **exactly** four integers – the quarterly
            net-sales figures.

    Returns:
        The annual total (integer, millions of USD).
    """

    return sum_quarterly_sales(values)


@_make_tool
def compute_average_tool(values: List[int]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: List of numeric values (ints or floats).

    Returns:
        The arithmetic mean as a float.
    """

    return compute_average(values)


@_make_tool
def get_full_year_net_sales_via_quarters_tool(division_name: str, year: int) -> int:
    """Return annual net-sales by aggregating the four quarters.

    Args:
        division_name: Business unit (e.g. ``"MST"``).
        year:          Fiscal year to retrieve (e.g. ``2015``).

    Returns:
        Full-year net-sales for the division, in millions of USD.
    """

    return get_full_year_net_sales_via_quarters(division_name, year)


@_make_tool
def get_mst_net_sales_legacy_tool(year: int) -> int:
    """Directly return MST net-sales for *year* from the legacy table.

    Args:
        year: Fiscal year (e.g. ``2013``).

    Returns:
        Net-sales for MST, in millions of USD, pulled from the deprecated but
        still-present ``mst_financials`` table.
    """

    return get_mst_net_sales_legacy(year)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_divisions_tool,
    get_available_metrics_tool,
    get_available_years_for_metric_tool,
    get_metric_value_tool,
    get_quarterly_sales_tool,
    sum_quarterly_sales_tool,
    compute_average_tool,
    get_full_year_net_sales_via_quarters_tool,
    get_mst_net_sales_legacy_tool,
]
