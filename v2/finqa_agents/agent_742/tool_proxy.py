from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the high-level helpers defined in ``tools_augmented.py`` as
*smolagents* tool objects.  Each wrapper is a super-thin shim whose sole
purpose is to add the ``@_make_tool`` decorator so that *smolagents* can turn
it into a JSON-schema-aware callable.

The global ``TOOLS`` list is the only public object imported by
``agent_runner.py`` – keep its order stable!
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool  # provided by the evaluation env

# ---------------------------------------------------------------------------
# Real implementations live in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    aggregate_vehicle_counts,
    compute_ratio,
    get_average_downtime,
    get_fuel_mix_for_unit,
    get_vehicle_count_for_unit,
    list_business_units,
    list_fleet_lines,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return the names of all business units in the company.

    Args:
        None
    Returns:
        A list with the *exact* business-unit names as stored in the DB.
    """

    return list_business_units()


@_make_tool
def list_fleet_lines_tool() -> List[str]:
    """Return the names of all fleet lines (e.g., "residential").

    Args:
        None
    Returns:
        A list of fleet-line names.
    """

    return list_fleet_lines()


@_make_tool
def get_vehicle_count_for_unit_tool(unit_name: str, line_name: str) -> Optional[int]:
    """Return the vehicle count for a business-unit / fleet-line pair.

    Args:
        unit_name: Exact name of the business unit (case-sensitive).
        line_name: Exact name of the fleet line (case-sensitive).
    Returns:
        The number of vehicles, or ``None`` if the pair is not present.
    """

    return get_vehicle_count_for_unit(unit_name, line_name)


@_make_tool
def aggregate_vehicle_counts_tool(line_name: str) -> int:
    """Return the company-wide total vehicle count for *line_name*.

    Args:
        line_name: Fleet line whose vehicles should be summed across *all*
            business units (e.g., "large-container").  The match is case-
            sensitive and must correspond exactly to the value in the DB.
    Returns:
        The aggregated vehicle count for the requested fleet line.
    """

    return aggregate_vehicle_counts(line_name)


@_make_tool
def compute_ratio_tool(numerator: int, denominator: int, round_to: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *round_to* decimals.

    Args:
        numerator: Value used as the dividend.
        denominator: Value used as the divisor (must not be zero).
        round_to: Number of decimal places to round the result to (default = 2).
    Returns:
        The ratio expressed as a floating-point number.
    """

    return compute_ratio(numerator, denominator, round_to=round_to)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def get_fuel_mix_for_unit_tool(unit_name: str) -> Dict[str, float]:
    """Return the percentage fuel mix for a given business unit (decoy).

    Args:
        unit_name: Name of the business unit (case-sensitive).
    Returns:
        Mapping of fuel type to its percentage share within the unit.
    """

    return get_fuel_mix_for_unit(unit_name)


@_make_tool
def get_average_downtime_tool(line_name: str) -> Optional[float]:
    """Return the average maintenance downtime for a fleet line (decoy).

    Args:
        line_name: Fleet line whose downtime statistic is requested.
    Returns:
        Average downtime in *days*, or ``None`` if no data exist.
    """

    return get_average_downtime(line_name)


###############################################################################
# Registry consumed by agent_runner.py                                        #
###############################################################################

TOOLS = [
    list_business_units_tool,
    list_fleet_lines_tool,
    get_vehicle_count_for_unit_tool,
    aggregate_vehicle_counts_tool,
    compute_ratio_tool,
    # Decoys
    get_fuel_mix_for_unit_tool,
    get_average_downtime_tool,
]
