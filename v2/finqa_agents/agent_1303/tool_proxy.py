from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Proxy module that exposes all finance-domain helper functions found in
``tools_augmented.py`` to HuggingFace *smolagents*.

The *smolagents* runtime expects every callable to be wrapped with the
``@smolagents.tools.tool`` decorator **and** that each docstring follows a
Google/NumPy style where *every argument and the return value* are
explicitly documented.  Failing to do so results in a
``DocstringParsingException`` at import-time.

The variable ``TOOLS`` – a list containing the decorated callables – is what
``agent_runner.py`` ultimately imports and feeds into the agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_business_units,
    fetch_business_unit_id,
    list_metric_names,
    fetch_metric_id,
    fetch_metric_value_by_ids,
    calculate_percentage,
    get_random_metric_value,
    get_average_metric_across_units,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return every business-unit name contained in the synthetic database.

    Returns:
        A list of business-unit names sorted alphabetically.
    """
    return list_business_units()


@_make_tool
def fetch_business_unit_id_tool(name: str) -> int:
    """Return the internal numeric identifier for a business-unit.

    Args:
        name: The business-unit name as returned by
            :pyfunc:`list_business_units_tool` (e.g., ``"Consolidated"``).

    Returns:
        The integer primary-key (``id``) of the requested business-unit.
    """
    return fetch_business_unit_id(name)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every metric name registered in the warehouse.

    Returns:
        A list of metric names sorted alphabetically.
    """
    return list_metric_names()


@_make_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier for a metric.

    Args:
        metric_name: Name of the metric, e.g., ``"non_interest_revenue"``.

    Returns:
        The integer primary-key (``id``) of the requested metric.
    """
    return fetch_metric_id(metric_name)


@_make_tool
def fetch_metric_value_by_ids_tool(
    business_unit_id: int, year: int, metric_id: int
) -> float:
    """Retrieve a concrete metric value recorded in the database.

    Args:
        business_unit_id: Row id from ``business_units`` table.
        year: Fiscal year of interest (e.g., ``2009``).
        metric_id: Row id from ``metrics`` table.

    Returns:
        The metric value expressed in millions of U.S. dollars.
    """
    return fetch_metric_value_by_ids(business_unit_id, year, metric_id)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> str:
    """Return ``numerator / denominator`` as a whole-number percentage string.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction – must be non-zero.

    Returns:
        Percentage such as ``"97%"`` rounded to the nearest whole percent.
    """
    return calculate_percentage(numerator, denominator)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_random_metric_value_tool(year: int) -> float:
    """Return a random metric value for the specified fiscal year.

    Args:
        year: Fiscal year (e.g., ``2008``) from which to sample a random
            metric observation.

    Returns:
        A randomly selected metric value (in millions of USD).  This tool is
        primarily a decoy and is *not* required for the optimal solution
        path.
    """
    return get_random_metric_value(year)


@_make_tool
def get_average_metric_across_units_tool(metric_name: str, year: int) -> float:
    """Return the average value of a metric across all business units.

    Args:
        metric_name: Name of the metric to average, e.g.,
            ``"net_interest_revenue"``.
        year: Fiscal year for which the average should be calculated.

    Returns:
        The average metric value across business units (in millions of USD).
        This function is supplied mainly as a distractor.
    """
    return get_average_metric_across_units(metric_name, year)

###############################################################################
# Public list (imported by agent_runner.py)                                   #
###############################################################################

TOOLS = [
    list_business_units_tool,
    fetch_business_unit_id_tool,
    list_metric_names_tool,
    fetch_metric_id_tool,
    fetch_metric_value_by_ids_tool,
    calculate_percentage_tool,
    get_random_metric_value_tool,
    get_average_metric_across_units_tool,
]
