from __future__ import annotations

"""tool_proxy.py
Expose the finance-domain helpers from ``tools_augmented.py`` as *smolagents*
compatible tools.  Each wrapper must contain a **complete Google-style
(docstring) specification** – the *smolagents* library converts the docstring
into a JSON schema at import-time and will raise if any argument or the return
value is undocumented.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

# ---------------------------------------------------------------------------
#  Business-logic functions that actually hit the SQLite knowledge-base
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_transactions as _list_all_transactions,
    get_transaction_id as _get_transaction_id,
    list_components as _list_components,
    sum_components_amount as _sum_components_amount,
    get_parties as _get_parties,
    list_payment_schedule as _list_payment_schedule,
    compute_percentage as _compute_percentage,
)

###############################################################################
#  Thin wrappers that satisfy *smolagents* strict docstring requirements
###############################################################################


@_make_tool  # type: ignore[misc]
def list_all_transactions_tool() -> List[str]:
    """Return the names of every stored M&A transaction.

    Returns:
        A list of transaction names sorted alphabetically.
    """

    return _list_all_transactions()


@_make_tool  # type: ignore[misc]
def get_transaction_id_tool(transaction_name: str) -> int:
    """Look up a deal and return its internal numeric identifier.

    Args:
        transaction_name: The exact transaction name as returned by
            ``list_all_transactions_tool``.

    Returns:
        The *primary-key* id (integer) for the requested transaction.
    """

    return _get_transaction_id(transaction_name)


@_make_tool  # type: ignore[misc]
def list_components_tool(transaction_id: int) -> List[Dict[str, Any]]:
    """List all consideration components for a given transaction.

    Args:
        transaction_id: Numeric id obtained from ``get_transaction_id_tool``.

    Returns:
        A list of dictionaries.  Each dict has the keys
        ``id, component_type, component_subtype, payment_timing, amount_thousands``.
    """

    return _list_components(transaction_id)


@_make_tool  # type: ignore[misc]
def sum_components_amount_tool(
    transaction_id: int,
    component_type: Optional[str] = None,
    payment_timing: Optional[str] = None,
) -> int:
    """Aggregate *amount_thousands* that match the optional filters.

    Args:
        transaction_id: Numeric id of the deal.
        component_type: Optional filter such as ``"cash"`` or ``"contingent"``.
        payment_timing: Optional filter – e.g. ``"immediate"`` or ``"deferred"``.

    Returns:
        The summed amount expressed **in thousands of U.S. dollars**.
    """

    return _sum_components_amount(transaction_id, component_type, payment_timing)


@_make_tool  # type: ignore[misc]
def get_parties_tool(transaction_id: int, role: Optional[str] = None) -> List[str]:
    """Return the parties associated with a transaction.

    Args:
        transaction_id: Numeric id of the deal.
        role: Optional role filter – one of ``"buyer"``, ``"seller"``,
            ``"advisor"`` or ``"target"``.  If *None* (default), all roles
            are returned.

    Returns:
        A list of party names sorted alphabetically.
    """

    return _get_parties(transaction_id, role)


@_make_tool  # type: ignore[misc]
def list_payment_schedule_tool(component_id: int) -> List[Dict[str, Any]]:
    """Retrieve the payment schedule for a specific consideration component.

    Args:
        component_id: Numeric id of the component (see
            ``list_components_tool`` for how to obtain it).

    Returns:
        A list of dictionaries with keys ``id, due_date, amount_thousands, paid_flag``.
    """

    return _list_payment_schedule(component_id)


@_make_tool  # type: ignore[misc]
def compute_percentage_tool(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Compute a percentage and format it as a string.

    Args:
        numerator: The numerator value (e.g., immediate cash in thousands).
        denominator: The denominator value (e.g., total consideration).
        decimals: Number of decimal places in the output (default **1**).

    Returns:
        A human-readable percentage string such as ``"72.4%"``.
    """

    return _compute_percentage(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
#  Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_transactions_tool,
    get_transaction_id_tool,
    list_components_tool,
    sum_components_amount_tool,
    get_parties_tool,
    list_payment_schedule_tool,
    compute_percentage_tool,
]
