from __future__ import annotations

"""Tool-proxy file that exposes the *augmented* finance-domain helpers
in a format that HuggingFace’s *smolagents* library understands.

Every function defined in tools_augmented.py is wrapped with
`@smolagents.tools.tool` so the LLM can discover and invoke it via the
ToolCallingAgent used in `agent_runner.py`.

The public surface of this module is a single constant – `TOOLS` – which is
an ordered list containing all wrapped tool objects.
"""

from typing import List

from tools_augmented import (
    list_available_bp_shifts,
    get_scenario_id_for_shift,
    list_years_for_scenario,
    get_core_interest_increase_mil,
    get_jv_interest_increase_mil,
    calculate_average,
    list_debt_instruments,
)

# Import the decorator used by *smolagents* to register tools
from smolagents.tools import tool as _make_tool

###############################################################################
#                             Tool wrappers                                   #
###############################################################################


@_make_tool
def list_available_bp_shifts_tool() -> List[int]:
    """Return every basis-point shift magnitude for which a scenario exists.

    Args:
        None
    Returns:
        Sorted list of available parallel-shift magnitudes in **basis points**.
    """

    return list_available_bp_shifts()


@_make_tool
def get_scenario_id_for_shift_tool(bp_shift: int) -> int:
    """Translate a *basis-point* shift (e.g. ``100``) into an internal scenario id.

    Args:
        bp_shift: Magnitude of the rate move, in basis points.
    Returns:
        Internal identifier that other tools use to reference the scenario.
    """

    return get_scenario_id_for_shift(bp_shift)


@_make_tool
def list_years_for_scenario_tool(scenario_id: int) -> List[int]:
    """List all fiscal years for which data exist under the supplied scenario.

    Args:
        scenario_id: Identifier returned by ``get_scenario_id_for_shift_tool``.
    Returns:
        Sorted list of fiscal years, e.g. ``[2010, 2011, 2012]``.
    """

    return list_years_for_scenario(scenario_id)


@_make_tool
def get_core_interest_increase_mil_tool(year: int, scenario_id: int) -> float:
    """Retrieve the consolidated increase in annual interest cost (USD millions).

    Args:
        year: Fiscal year (e.g. 2011).
        scenario_id: Scenario identifier (see ``get_scenario_id_for_shift_tool``).
    Returns:
        Consolidated interest-expense impact, expressed in millions of USD.
    """

    return get_core_interest_increase_mil(year, scenario_id)


@_make_tool  # Distractor – not required for optimal solution
def get_jv_interest_increase_mil_tool(year: int, scenario_id: int) -> float:
    """Return the *joint-venture* portion of the interest-cost sensitivity.

    Args:
        year: Fiscal year.
        scenario_id: Scenario identifier.
    Returns:
        Joint-venture interest-expense impact in millions of USD.
    """

    return get_jv_interest_increase_mil(year, scenario_id)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: Sequence of numeric values.
    Returns:
        The average (``0.0`` if the list is empty).
    """

    return calculate_average(values)


@_make_tool  # Pure noise – adds realism
def list_debt_instruments_tool() -> List[str]:
    """List the names of various outstanding debt instruments (irrelevant).

    Args:
        None
    Returns:
        List of instrument names.
    """

    return list_debt_instruments()


###############################################################################
# Public export – ordered list of the tool objects consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_bp_shifts_tool,
    get_scenario_id_for_shift_tool,
    list_years_for_scenario_tool,
    get_core_interest_increase_mil_tool,
    get_jv_interest_increase_mil_tool,
    calculate_average_tool,
    list_debt_instruments_tool,
]