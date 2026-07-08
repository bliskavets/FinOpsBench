from __future__ import annotations

"""tool_proxy.py

This module exposes a list called ``TOOLS`` that is imported by *agent_runner.py*.
Each entry in ``TOOLS`` is a smolagents-compatible wrapper around a function
implemented in *tools_augmented.py*.

The wrappers are created with ``@_make_tool`` so that smolagents can generate
JSON-schemas from the docstrings and perform structured tool-calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_contract_type_id,
    list_all_contract_type_ids,
    get_notional_amount,
    calculate_percentage,
    get_quarterly_notional,
    get_designations_for_contract,
)

###############################################################################
# Primary tools needed to solve the financial-analytics task
###############################################################################


@_make_tool
def get_contract_type_id_tool(contract_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a derivative contract type.

    Args:
        contract_name: Human-readable contract-type name, e.g. "interest rate contracts".

    Returns:
        Unique integer identifier corresponding to *contract_name*.
    """

    return get_contract_type_id(contract_name)


@_make_tool
def list_all_contract_type_ids_tool(year: int) -> List[int]:  # noqa: D401
    """List every contract-type identifier that has notional data for a year.

    Args:
        year: Fiscal year for which identifiers should be returned (e.g. 2012).

    Returns:
        A list of *contract_type_id* integers available for *year*.
    """

    return list_all_contract_type_ids(year)


@_make_tool
def get_notional_amount_tool(year: int, contract_type_id: int) -> float:  # noqa: D401
    """Fetch the annual notional amount for a contract in a given year.

    Args:
        year: Fiscal year (e.g. 2012).
        contract_type_id: Internal identifier of the contract type.

    Returns:
        Notional amount in millions of USD for the specified contract & year.
    """

    return get_notional_amount(year, contract_type_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:  # noqa: D401
    """Compute *part / whole × 100* rounded to one decimal place.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Percentage result rounded to one decimal place (e.g. 72.4).
    """

    return calculate_percentage(part, whole)

###############################################################################
# Supplementary / distractor tools – not required for the optimal reasoning
###############################################################################


@_make_tool
def get_quarterly_notional_tool(year: int, quarter: int, contract_type_id: int) -> float:  # noqa: D401
    """Return quarterly notional amount (in millions). *Distractor tool.*

    Args:
        year: Fiscal year (e.g. 2012).
        quarter: Quarter number (1-4).
        contract_type_id: Internal identifier for the contract type.

    Returns:
        Quarterly notional amount in millions of USD.
    """

    return get_quarterly_notional(year, quarter, contract_type_id)


@_make_tool
def get_designations_for_contract_tool(year: int, contract_type_id: int) -> List[str]:  # noqa: D401
    """List hedging designations attached to a contract. *Distractor tool.*

    Args:
        year: Fiscal year.
        contract_type_id: Internal identifier for the contract type.

    Returns:
        A list of hedging-designation names (strings).
    """

    return get_designations_for_contract(year, contract_type_id)

###############################################################################
# Aggregate the wrappers into the list expected by *agent_runner.py*
###############################################################################

TOOLS = [
    get_contract_type_id_tool,
    list_all_contract_type_ids_tool,
    get_notional_amount_tool,
    calculate_percentage_tool,
    get_quarterly_notional_tool,        # distractor
    get_designations_for_contract_tool, # distractor
]
