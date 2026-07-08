from __future__ import annotations

# ---------------------------------------------------------------------------
# tool_proxy.py
# ---------------------------------------------------------------------------
# This file exposes the exact same helper-functions found in *tools_augmented.py*
# but decorates them with HuggingFace *smolagents*’s `@tool` decorator so that
# `agent_runner.py` can import a ready-to-use TOOLS list.
# ---------------------------------------------------------------------------

from typing import List, Dict, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_accounts,
    get_account_id_by_name,
    list_years,
    get_account_balance,
    list_movements_for_account_year,
)

###############################################################################
# 1.  Thin wrappers around the low-level helpers                              #
###############################################################################


@_make_tool
def list_available_accounts_tool() -> List[str]:
    """Return **all** account names present in the ledger (alphabetical).

    Helpful for exploration but also introduces noise because many accounts are
    irrelevant to the target question.

    Returns:
        List[str]: A list containing every account name.
    """

    return list_available_accounts()


@_make_tool
def get_account_id_by_name_tool(account_name: str) -> int:
    """Resolve an *account name* to its numeric identifier.

    Args:
        account_name: Exact name of the account (case-insensitive matching is
            handled inside the helper).
    Returns:
        The corresponding `account_id` integer.
    """

    return get_account_id_by_name(account_name)


@_make_tool
def list_years_tool() -> List[int]:
    """Return all calendar years available in the database (ascending)."""

    return list_years()


@_make_tool
def get_account_balance_tool(account_id: int, year: int, snapshot_type: str) -> Union[int, float]:
    """Return the BEGIN or END balance for the specified account & year.

    Args:
        account_id: Numeric identifier obtained via `get_account_id_by_name_tool`.
        year: Calendar year of interest (e.g., 2010).
        snapshot_type: Either "BEGIN" or "END" (case-sensitive).

    Returns:
        The requested balance amount.
    """

    return get_account_balance(account_id, year, snapshot_type)  # type: ignore[arg-type]


@_make_tool
def list_movements_for_account_year_tool(account_id: int, year: int) -> List[Dict[str, Union[str, float]]]:
    """Return *all* movement rows booked to an account in a given year.

    Args:
        account_id: Numeric identifier of the account.
        year: Calendar year (e.g., 2010).

    Returns:
        A list of dicts, each containing keys: ``movement_code``, ``description``,
        and ``amount``.
    """

    return list_movements_for_account_year(account_id, year)


###############################################################################
# 2.  Aggregate exported tools list                                           #
###############################################################################

TOOLS = [
    list_available_accounts_tool,
    get_account_id_by_name_tool,
    list_years_tool,
    get_account_balance_tool,
    list_movements_for_account_year_tool,
]
