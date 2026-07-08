"""tool_proxy.py
──────────────────
Acts as a thin *adapter* between the underlying domain helpers defined in
``tools_augmented.py`` and the HuggingFace *smolagents* framework used by
``agent_runner.py``.

For every helper that should be visible to the LLM we create a wrapper that

1. Is decorated with ``@_make_tool`` so that *smolagents* can auto-generate the
   proper JSON schema, and
2. Simply forwards the call to the real implementation.

Finally we expose **TOOLS** – the list of all wrappers – exactly as expected by
``agent_runner.py``.
"""
from __future__ import annotations

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_hedge_types as _list_hedge_types,
    list_contracts_for_type as _list_contracts_for_type,
    list_years_for_contract as _list_years_for_contract,
    get_contract_notional_year as _get_contract_notional_year,
    convert_to_billions as _convert_to_billions,
    aggregate_notional_for_type_year as _aggregate_notional_for_type_year,
    get_average_notional_for_type as _get_average_notional_for_type,
)

###############################################################################
# Wrapper functions – exposed to the LLM
###############################################################################


@_make_tool
def list_hedge_types_tool() -> List[str]:
    """Return every hedge category present in the finance database."""

    return _list_hedge_types()


@_make_tool
def list_contracts_for_type_tool(hedge_type: str) -> List[str]:
    """Given a hedge *category* (e.g. ``"foreign_currency"``) return all hedge
    contracts that belong to it.

    Args:
        hedge_type: Hedge category name.
    Returns:
        A list of contract names.
    """

    return _list_contracts_for_type(hedge_type)


@_make_tool
def list_years_for_contract_tool(contract_name: str) -> List[int]:
    """Return the list of fiscal years for which *contract_name* has a recorded
    notional amount.

    Args:
        contract_name: Exact contract identifier.
    Returns:
        Sorted list of years.
    """

    return _list_years_for_contract(contract_name)


@_make_tool
def get_contract_notional_year_tool(contract_name: str, year: int) -> Tuple[float, str]:
    """Return the notional amount and its unit (``"billion"``/``"million"``) for
    a given *contract* in a specific *year*.

    Args:
        contract_name: Hedge contract name.
        year: Fiscal year.
    Returns:
        Tuple ``(value, unit)`` where *value* is numeric and *unit* is a string.
    """

    return _get_contract_notional_year(contract_name, year)


@_make_tool
def convert_to_billions_tool(value: float, unit: str) -> float:
    """Convert an amount expressed in *unit* (billion/million) to **billions**.

    Args:
        value: Numeric amount.
        unit: Unit of measure (case-insensitive variants accepted).
    Returns:
        Value converted to billions.
    """

    return _convert_to_billions(value, unit)


@_make_tool
def aggregate_notional_for_type_year_tool(hedge_type: str, year: int) -> float:
    """Aggregate (sum) all contract notionals – already converted to billions –
    for *hedge_type* in *year*.

    Args:
        hedge_type: Hedge category.
        year: Fiscal year.
    Returns:
        Aggregate notional in billions.
    """

    return _aggregate_notional_for_type_year(hedge_type, year)


@_make_tool
def get_average_notional_for_type_tool(hedge_type: str) -> float:
    """Return the multi-year *average* notional (in billions) for a hedge type.

    Args:
        hedge_type: Hedge category.
    Returns:
        Average notional in billions.
    """

    return _get_average_notional_for_type(hedge_type)

###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_hedge_types_tool,
    list_contracts_for_type_tool,
    list_years_for_contract_tool,
    get_contract_notional_year_tool,
    convert_to_billions_tool,
    aggregate_notional_for_type_year_tool,
    get_average_notional_for_type_tool,  # included even though it's a decoy
]