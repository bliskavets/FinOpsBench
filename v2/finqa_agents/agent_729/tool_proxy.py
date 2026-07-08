from __future__ import annotations

"""tool_proxy.py
=================
This module exposes the **exact same** helpers that live in *tools_augmented.py*
as JSON-callable tools for the *smolagents* framework used by *agent_runner.py*.
The only things we do here are:
1.  Import the underlying Python helpers.
2.  Wrap each helper with the `@_make_tool` decorator so smolagents can turn
    them into function-calling tools.
3.  Publish them via the `TOOLS` list so *agent_runner.py* can pick them up.

Nothing else about their behaviour is changed.
"""

from typing import List, Dict, Tuple, Optional, Any

from tools_augmented import (
    list_accounts,
    get_account_id,
    get_journal_entries,
    get_allowance_end_balance,
    compute_percentage_change,
    get_random_noise_account,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers – docstrings are *mandatory* so smolagents can derive schemas #
###############################################################################

@_make_tool
def list_accounts_tool() -> List[Tuple[str, str]]:
    """Return all ledger accounts.

    Returns:
        List[Tuple[str, str]]: Every tuple is ``(account_code, account_name)``.
    """
    return list_accounts()


@_make_tool
def get_account_id_tool(account_code: str) -> int:
    """Translate an account code into its numeric *account_id*.

    Args:
        account_code: The ledger account code (e.g., "AR-ALW").

    Returns:
        The integer identifier used internally by the database.
    """
    return get_account_id(account_code)


@_make_tool
def get_journal_entries_tool(
    account_code: str,
    entry_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Fetch journal rows for a given account with optional filters.

    Args:
        account_code: Ledger account code to query.
        entry_type: Filter by entry type ("BEGIN", "INCREASE", "RECOVERY", "END").
        fiscal_year: Only return rows for this fiscal year (e.g., 2010).

    Returns:
        List of dicts – each has keys ``fiscal_year``, ``entry_type`` and
        ``amount_usd_k``.
    """
    return get_journal_entries(account_code, entry_type=entry_type, fiscal_year=fiscal_year)


@_make_tool
def get_allowance_end_balance_tool(account_code: str, year: int) -> int:
    """Return the year-end ("END") balance for the specified account and year.

    Args:
        account_code: Ledger account code (e.g., "AR-ALW").
        year: Fiscal year (e.g., 2010).

    Returns:
        Ending balance expressed in **thousands of USD**.
    """
    return get_allowance_end_balance(account_code, year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute ``(new_value − old_value) / old_value * 100``.

    Args:
        new_value: The more recent numeric value.
        old_value: The baseline numeric value.

    Returns:
        Percentage change. Negative result => decrease.
    """
    return compute_percentage_change(new_value, old_value)


@_make_tool
def get_random_noise_account_tool() -> Tuple[str, str]:
    """Return a random (and likely irrelevant) allowance account.

    Returns:
        ``(account_code, account_name)`` for a non-receivable allowance account.
    """
    return get_random_noise_account()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_accounts_tool,
    get_account_id_tool,
    get_journal_entries_tool,
    get_allowance_end_balance_tool,
    compute_percentage_change_tool,
    get_random_noise_account_tool,
]
