from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Convert the helper functions defined in *tools_augmented.py* into
`smolagents.tools.Tool` objects so that they can be consumed by
`agent_runner.py`.

Every wrapper is decorated with `@_make_tool`, which inspects the
function's signature **and its docstring** to build an OpenAI-compatible
JSON schema.  Therefore, *every parameter must be documented* under an
"Args:" section – otherwise `smolagents` will raise a
`DocstringParsingException`.

The resulting Tool objects are collected in the public ``TOOLS`` list
that `agent_runner.py` imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years_with_fuel_hedges,
    list_fuel_hedge_contracts,
    get_hedged_gallons,
    calculate_ratio,
    list_recycling_contracts,
    get_counterparty_name,
)

# ---------------------------------------------------------------------------
# Core tools required for solving the task
# ---------------------------------------------------------------------------


@_make_tool
def list_years_with_fuel_hedges_tool() -> List[int]:
    """Return every fiscal year for which at least one diesel fuel-hedge
    contract exists.

    Returns:
        List[int]: Sorted list of fiscal years (e.g., ``[2014, 2015, 2016]``).
    """

    return list_years_with_fuel_hedges()


@_make_tool
def list_fuel_hedge_contracts_tool(year: int) -> List[str]:
    """Return all diesel fuel-hedge contract IDs for a given fiscal year.

    Args:
        year (int): The fiscal year of interest (e.g., ``2014``).

    Returns:
        List[str]: Contract identifiers (e.g., ``["FH14A", "FH14B"]``).
    """

    return list_fuel_hedge_contracts(year)


@_make_tool
def get_hedged_gallons_tool(contract_id: str) -> int:
    """Return the number of diesel gallons hedged by the specified contract.

    Args:
        contract_id (str): Fuel-hedge contract identifier (e.g., ``"FH14A"``).

    Returns:
        int: Gallons hedged under the contract (e.g., ``10000000``).
    """

    return get_hedged_gallons(contract_id)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to the chosen precision.

    Args:
        numerator (float): Value used as the ratio's numerator.
        denominator (float): Value used as the ratio's denominator.
        precision (int, optional): Decimal places for rounding. Defaults to ``2``.

    Returns:
        float: Rounded ratio.
    """

    return calculate_ratio(numerator, denominator, precision)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required for the optimal plan)
# ---------------------------------------------------------------------------


@_make_tool
def list_recycling_contracts_tool(year: int) -> List[str]:
    """Return recycling-commodity hedge contract IDs for the supplied year.

    Args:
        year (int): Fiscal year for which to retrieve recycling hedge contracts.

    Returns:
        List[str]: Recycling hedge contract IDs (e.g., ``["RC14A", "RC14B"]``).
    """

    return list_recycling_contracts(year)


@_make_tool
def get_counterparty_name_tool(counterparty_id: str) -> Optional[str]:
    """Return the human-readable name of a counter-party.

    Args:
        counterparty_id (str): Internal counter-party identifier (e.g., ``"C1"``).

    Returns:
        Optional[str]: Counter-party name if found, else ``None``.
    """

    return get_counterparty_name(counterparty_id)


# ---------------------------------------------------------------------------
# Public export used by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_years_with_fuel_hedges_tool,
    list_fuel_hedge_contracts_tool,
    get_hedged_gallons_tool,
    calculate_ratio_tool,
    # Distraction tools ----------------------------------------------------
    list_recycling_contracts_tool,
    get_counterparty_name_tool,
]
