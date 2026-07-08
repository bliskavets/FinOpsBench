from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the database-helper functions implemented in ``tools_augmented.py`` to
HuggingFace’s *smolagents* runtime.  Each helper is wrapped with the
``@tool`` decorator so the agent can call it by name.  The resulting callable
objects are collected in the **TOOLS** list, which ``agent_runner.py`` imports
at run-time.

Only a very thin shim is needed – no additional logic is performed here.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_contract_names,
    fetch_contract_id_by_name,
    fetch_lease_payment_amount,
    fetch_present_value_for_contract,
    list_all_lessees,          # decoy helpers – add noise for the agent
    fetch_total_lease_payments,  # decoy helpers – add noise for the agent
    fetch_interest_component,    # decoy helpers – add noise for the agent
)

################################################################################
# Core tools required to solve the task
################################################################################


@_make_tool
def list_available_contract_names_tool() -> List[str]:
    """Return all lease-contract names stored in the database.

    Returns:
        List[str]: Sorted list of contract names.
    """

    return list_available_contract_names()


@_make_tool
def fetch_contract_id_by_name_tool(contract_name: str) -> Optional[int]:
    """Map a human-readable contract name to its internal identifier.

    Args:
        contract_name: A value returned by ``list_available_contract_names_tool``.

    Returns:
        Optional[int]: Numeric ``contract_id`` for *contract_name*, or ``None``
        if no match exists.
    """

    return fetch_contract_id_by_name(contract_name)


@_make_tool
def fetch_lease_payment_amount_tool(contract_id: int, year_label: str) -> Optional[int]:
    """Return the minimum lease payment amount in *thousands* of USD.

    Args:
        contract_id: Internal identifier for the contract.
        year_label: Year label in the payment schedule (e.g. "2022").

    Returns:
        Optional[int]: Lease-payment amount (thousands of USD) or ``None`` if
        unavailable.
    """

    return fetch_lease_payment_amount(contract_id, year_label)


@_make_tool
def fetch_present_value_for_contract_tool(contract_id: int) -> Optional[int]:
    """Return the present value of net minimum lease payments for a contract.

    Args:
        contract_id: Internal contract identifier.

    Returns:
        Optional[int]: Present value (thousands of USD) or ``None`` if missing.
    """

    return fetch_present_value_for_contract(contract_id)


################################################################################
# Supplementary / distraction tools – not needed for the optimal plan
################################################################################


@_make_tool
def list_all_lessees_tool() -> List[str]:
    """List all unique lessee names contained in the contracts table.

    Returns:
        List[str]: Sorted list of lessee names.
    """

    return list_all_lessees()


@_make_tool
def fetch_total_lease_payments_tool(contract_id: int) -> Optional[int]:
    """Return the *total* minimum lease payments row for a contract.

    Args:
        contract_id: Internal contract identifier.

    Returns:
        Optional[int]: Total lease payments (thousands of USD) or ``None`` if
        not stored.
    """

    return fetch_total_lease_payments(contract_id)


@_make_tool
def fetch_interest_component_tool(contract_id: int, year_label: str) -> Optional[int]:
    """Return the interest component for a contract/year.

    Args:
        contract_id: Internal contract identifier.
        year_label: Year label (e.g. "2022").

    Returns:
        Optional[int]: Interest component (thousands of USD) or ``None``.
    """

    return fetch_interest_component(contract_id, year_label)


# ---------------------------------------------------------------------------
# Public export – list of tool callables that the agent_runner imports.
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_contract_names_tool,
    fetch_contract_id_by_name_tool,
    fetch_lease_payment_amount_tool,
    fetch_present_value_for_contract_tool,
    # Decoy tools
    list_all_lessees_tool,
    fetch_total_lease_payments_tool,
    fetch_interest_component_tool,
]
