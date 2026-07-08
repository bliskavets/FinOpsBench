from __future__ import annotations

"""Tool-proxy module exposing the augmented finance-domain helpers to
`smolagents`.  The *only* public artifact is the `TOOLS` list which is
imported by `agent_runner.py`.

Each wrapper uses `@_make_tool` so that smolagents can derive a JSON
schema automatically and decide when to invoke the tool during the chat.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain functions (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_account_names,
    get_account_id_by_name,
    list_fiscal_years,
    get_transaction_amount,
    compute_percentage_change,
    get_total_sales_revenue,              # distraction
    get_warranty_reserve_yearly_snapshot,  # distraction
)

# ============================= TOOL WRAPPERS ==============================
# Each public function below is a *thin* wrapper whose sole purpose is to
# expose a clean, JSON-schema-friendly signature to smolagents.  All heavy
# lifting remains inside `tools_augmented`.
# ===========================================================================


@_make_tool
def list_account_names_tool() -> List[str]:
    """Return all general-ledger account names (alphabetical order)."""

    return list_account_names()


@_make_tool
def get_account_id_by_name_tool(account_name: str) -> int:
    """Translate a human-readable `account_name` into its internal identifier.

    Args:
        account_name (str): Exact GL account name (e.g. "Warranty Reserve").

    Returns:
        int: Numeric id of the requested account.
    """

    return get_account_id_by_name(account_name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal-year label that exists in the database (ascending)."""

    return list_fiscal_years()


@_make_tool
def get_transaction_amount_tool(year: int, txn_type: str, account_name: str) -> float:
    """Fetch the amount (thousands USD) for `txn_type` of `account_name` in `year`.

    Args:
        year (int): Fiscal year (e.g. 2006).
        txn_type (str): One of "opening", "addition", "repair", "closing".
        account_name (str): Human-readable account (e.g. "Warranty Reserve").

    Returns:
        float: Amount in thousands of dollars.
    """

    return get_transaction_amount(year, txn_type, account_name)


@_make_tool
def compute_percentage_change_tool(begin_balance: float, end_balance: float) -> str:
    """Return percentage change from `begin_balance` to `end_balance`.

    Args:
        begin_balance (float): Balance at period start.
        end_balance (float): Balance at period end.

    Returns:
        str: Change formatted with one decimal place and trailing "%".
    """

    return compute_percentage_change(begin_balance, end_balance)


# ---------------------- Noise / non-essential wrappers ----------------------

@_make_tool
def get_total_sales_revenue_tool(year: int) -> float:
    """Return total *sales* revenue recorded in `year` (irrelevant to task).

    Args:
        year (int): Fiscal year label.

    Returns:
        float: Revenue in USD.
    """

    return get_total_sales_revenue(year)


@_make_tool
def get_warranty_reserve_yearly_snapshot_tool(year: int) -> Dict[str, float]:
    """Return mapping {txn_type → amount} for Warranty Reserve in `year`.

    Args:
        year (int): Fiscal year label.

    Returns:
        dict[str, float]: Keys are transaction types; values amounts (kUSD).
    """

    return get_warranty_reserve_yearly_snapshot(year)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_account_names_tool,
    get_account_id_by_name_tool,
    list_fiscal_years_tool,
    get_transaction_amount_tool,
    compute_percentage_change_tool,
    get_total_sales_revenue_tool,              # noise
    get_warranty_reserve_yearly_snapshot_tool,  # noise
]