from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
`smolagents` Tool objects so that *agent_runner.py* can simply import the
`TOOLS` list and pass it to `ToolCallingAgent`.

IMPORTANT:  `smolagents` auto-generates a JSON schema for each tool based on
its docstring.  Therefore **every argument appearing in the function
signature MUST be documented explicitly** under an "Args:" section, otherwise
an exception will be raised (see the traceback in the task description).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_vehicle_count,
    aggregate_vehicle_counts,
    get_fuel_share_percent,
    calculate_absolute_number_from_percentage,
    get_misc_metric,
    get_average_age,
)

###############################################################################
# 1.  Core tools (required for the optimal reasoning path)
###############################################################################

@_make_tool
def list_business_units_tool() -> List[str]:
    """Return the names of all business-unit segments.

    Args:
        None
    Returns:
        A list of business-unit names, e.g. ["residential", "small-container"].
    """
    return list_business_units()


@_make_tool
def get_vehicle_count_tool(year: int, business_unit: str) -> int:
    """Retrieve the number of vehicles for *business_unit* in *year*.

    Args:
        year: Calendar year of interest (e.g. **2017**).
        business_unit: Name of the business unit (e.g. "residential").
    Returns:
        Vehicle count as an integer.
    """
    return get_vehicle_count(year, business_unit)


@_make_tool
def aggregate_vehicle_counts_tool(year: int, business_units: Optional[List[str]] = None) -> int:
    """Return the sum of vehicle counts for *year* across *business_units*.

    Args:
        year: Calendar year whose fleet size should be aggregated.
        business_units: Optional list of business-unit names to include in the
            aggregation.  When *None* (default) all business units are used.
    Returns:
        Total fleet size (integer) for the specified parameters.
    """
    return aggregate_vehicle_counts(year, business_units)


@_make_tool
def get_fuel_share_percent_tool(year: int, fuel_type: str) -> float:
    """Return the fleet share (percentage) of *fuel_type* in *year*.

    Args:
        year: Calendar year (e.g. 2017).
        fuel_type: Fuel type identifier (e.g. "CNG").
    Returns:
        Share of the total fleet powered by the specified fuel – expressed as
        a percentage in the range 0–100.
    """
    return get_fuel_share_percent(year, fuel_type)


@_make_tool
def calculate_absolute_number_from_percentage_tool(percentage: float, absolute_total: int) -> int:
    """Convert *percentage* of *absolute_total* into a rounded absolute number.

    Args:
        percentage: Percentage share (0–100) to apply.
        absolute_total: Denominator on which the percentage acts (e.g. total
            fleet size).
    Returns:
        The corresponding absolute number, rounded to the nearest integer.
    """
    return calculate_absolute_number_from_percentage(percentage, absolute_total)

###############################################################################
# 2.  Supplementary / decoy tools – not essential for the main answer
###############################################################################

@_make_tool
def get_misc_metric_tool(year: int, metric_name: str) -> float:
    """Fetch an arbitrary metric value from the *misc_metrics* table.

    Args:
        year: Calendar year for which the metric is requested.
        metric_name: Identifier of the metric (e.g. "operating_margin").
    Returns:
        The metric value as a float.
    """
    return get_misc_metric(year, metric_name)


@_make_tool
def get_average_age_tool(year: int, business_unit: str) -> float:
    """Return the average vehicle age (years) for *business_unit* in *year*.

    Args:
        year: Calendar year (e.g. 2017).
        business_unit: Name of the business unit (e.g. "large-container").
    Returns:
        Average vehicle age in years (float).
    """
    return get_average_age(year, business_unit)

# ---------------------------------------------------------------------------
# List of Tool objects that *agent_runner.py* expects
# ---------------------------------------------------------------------------
TOOLS = [
    list_business_units_tool,
    get_vehicle_count_tool,
    aggregate_vehicle_counts_tool,
    get_fuel_share_percent_tool,
    calculate_absolute_number_from_percentage_tool,
    # Decoys
    get_misc_metric_tool,
    get_average_age_tool,
]
