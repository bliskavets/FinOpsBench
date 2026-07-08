from __future__ import annotations

"""Tool-proxy module exposing the augmented financial helpers to *smolagents*.

The agent_runner.py script expects two things:
1. This file to be importable as ``tool_proxy``.
2. A global variable named ``TOOLS`` containing a list of *smolagents*‐compatible
   tool functions.  Each tool is a very thin wrapper around the real helper
   already implemented in *tools_augmented.py* – the wrapper only adds the
   decorator required by *smolagents* as well as a descriptively complete
   docstring.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_business_units,
    get_business_unit_id,
    get_firm_metric,
    get_annual_metric,
    calculate_percentage,
    get_random_financial_fact,
)

###############################################################################
# Primary analytical tools
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return the names of all business units stored in the synthetic database.

    Returns:
        List[str]: Alphabetically sorted list of business-unit names.
    """

    return list_business_units()


@_make_tool
def get_business_unit_id_tool(name: str) -> int:
    """Translate a business-unit *name* (e.g. ``"CIB Markets"``) to its
    internal numeric identifier used within the database schema.

    Args:
        name (str): Human-readable business-unit name.

    Returns:
        int: Primary-key corresponding to the supplied *name*.
    """

    return get_business_unit_id(name)


@_make_tool
def get_firm_metric_tool(year: int, metric: str) -> float:
    """Fetch a firm-level metric (i.e. not tied to any specific business unit).

    Args:
        year (int): Fiscal year of interest (e.g. ``2016``).
        metric (str): Metric identifier such as ``"net_interest_income_managed"``.

    Returns:
        float: Numeric value of the requested metric for the given year.
    """

    return get_firm_metric(year, metric)


@_make_tool
def get_annual_metric_tool(year: int, business_unit_id: int, metric: str) -> float:
    """Retrieve a metric specific to *both* a fiscal year and business unit.

    Args:
        year (int): Fiscal year (e.g. ``2016``).
        business_unit_id (int): Internal identifier obtained from
            :pyfunc:`get_business_unit_id_tool`.
        metric (str): Metric name such as ``"net_interest_income"``.

    Returns:
        float: Requested metric value.
    """

    return get_annual_metric(year, business_unit_id, metric)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole* with configurable precision.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value (must be non-zero).
        decimals (int, optional): Number of decimal places – defaults to ``1``.

    Returns:
        str: Percentage formatted string, e.g. ``"13.4%"``.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Distraction / flavour tool – not required for solving the core task
###############################################################################


@_make_tool
def get_random_financial_fact_tool() -> str:
    """Return a random fun fact about JPMorgan Chase (mostly irrelevant)."""

    return get_random_financial_fact()

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_business_units_tool,
    get_business_unit_id_tool,
    get_firm_metric_tool,
    get_annual_metric_tool,
    calculate_percentage_tool,
    get_random_financial_fact_tool,
]
