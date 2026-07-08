from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin adapter that exposes the domain–specific helper functions from
``tools_augmented.py`` to the *smolagents* framework.  Each helper is wrapped
with the ``@tool`` decorator so that the LLM can discover and invoke them while
solving the task.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# Domain helpers -------------------------------------------------------------
from tools_augmented import (
    find_loss_id,
    get_component_breakdown,
    get_contract_id,
    get_unrealized_loss_balance,
    list_years_for_contract,
    sum_components,
)

###############################################################################
# Wrapper functions – one per public helper                                   #
###############################################################################

@_make_tool
def get_contract_id_tool(contract_type: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for a derivative *contract_type*.

    Args:
        contract_type: Human-readable contract description, e.g. "interest rate swaps".
    Returns:
        Integer ``contract_id`` used in the database.
    """
    return get_contract_id(contract_type)


@_make_tool
def list_years_for_contract_tool(contract_id: int) -> List[int]:  # noqa: D401
    """List fiscal years that have unrealised-loss data for *contract_id*.

    Args:
        contract_id: Identifier obtained via ``get_contract_id_tool``.
    Returns:
        Sorted list of years (integers).
    """
    return list_years_for_contract(contract_id)


@_make_tool
def find_loss_id_tool(contract_id: int, year: int) -> int:  # noqa: D401
    """Return the primary-key (*loss_id*) for a (contract, year) pair.

    Args:
        contract_id: Numeric contract identifier.
        year: Fiscal year (e.g. 2009).
    Returns:
        ``loss_id`` integer.
    """
    return find_loss_id(contract_id, year)


@_make_tool
def get_unrealized_loss_balance_tool(contract_id: int, year: int) -> int:  # noqa: D401
    """Fetch the AOCI balance (in thousands USD) for a contract & year.

    Args:
        contract_id: Numeric contract identifier.
        year: Fiscal year (e.g. 2009).
    Returns:
        Balance in *thousands* of USD.
    """
    return get_unrealized_loss_balance(contract_id, year)


@_make_tool
def get_component_breakdown_tool(loss_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return the component-level breakdown for a particular *loss_id* record.

    Args:
        loss_id: Primary-key of the ``unrealized_losses`` table.
    Returns:
        List of dictionaries with keys ``component_name`` & ``component_kusd``.
    """
    return get_component_breakdown(loss_id)


@_make_tool
def sum_components_tool(loss_id: int) -> int:  # noqa: D401
    """Sum the component amounts for a *loss_id*; equals the yearly balance.

    Args:
        loss_id: Primary-key of the loss record.
    Returns:
        Integer sum of ``component_kusd`` values.
    """
    return sum_components(loss_id)


###############################################################################
# Public list of Tool objects expected by *agent_runner.py*                   #
###############################################################################

TOOLS = [
    get_contract_id_tool,
    list_years_for_contract_tool,
    find_loss_id_tool,
    get_unrealized_loss_balance_tool,
    get_component_breakdown_tool,
    sum_components_tool,
]
