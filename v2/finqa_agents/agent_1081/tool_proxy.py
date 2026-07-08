from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the exact same helper functions defined in *tools_augmented.py* as
JSON-schema aware *smolagents* tools so that `agent_runner.py` can import them
and wire them into a `ToolCallingAgent`.

The pattern mirrors the positive example supplied in the instructions:
  1.   Import the raw helper from *tools_augmented.py*.
  2.   Wrap it with the `@_make_tool` decorator from *smolagents* so the LLM
       sees the proper schema and can call the function.
  3.   Add the decorated wrapper to the public `TOOLS` list expected by
       `agent_runner.py`.

Only the six functions relevant to the scenario are exposed — any additional
helpers in *tools_augmented.py* are intentionally omitted to keep the action
space focused.
"""

from typing import List, Dict

# Domain helpers -------------------------------------------------------------
from tools_augmented import (
    list_all_accounts,
    get_account_id_by_name,
    get_account_category,
    get_beginning_balance,
    calculate_percent_change,
    get_total_transactions,
)

# smolagents helper ----------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# 🛠️  Wrap raw helper functions so the LLM can invoke them via tool-calling
###############################################################################


@_make_tool
def list_all_accounts_tool() -> List[str]:
    """Return the names of every general-ledger account, sorted alphabetically.

    Returns:
        List[str]: All account names present in the synthetic finance database.
    """
    return list_all_accounts()


@_make_tool
def get_account_id_by_name_tool(account_name: str) -> int:
    """Resolve an account’s internal *account_id* given its canonical name.

    Args:
        account_name: Exact ledger account name (e.g., "Cash and Cash Equivalents").

    Returns:
        int: The numeric identifier used internally by the database.
    """
    return get_account_id_by_name(account_name)


@_make_tool
def get_account_category_tool(account_name: str) -> str:
    """Return the category (Asset, Liability, etc.) for a given account.

    Args:
        account_name: Exact ledger account name.

    Returns:
        str: The account’s category.
    """
    return get_account_category(account_name)


@_make_tool
def get_beginning_balance_tool(account_id: int, year: int) -> float:
    """Fetch the beginning-of-year balance for an account and fiscal year.

    Args:
        account_id: Internal identifier obtained from ``get_account_id_by_name``.
        year: Fiscal year of interest (e.g., 2017).

    Returns:
        float: Beginning-of-year balance (in millions of USD).
    """
    return get_beginning_balance(account_id, year)


@_make_tool
def calculate_percent_change_tool(previous_balance: float, current_balance: float) -> float:
    """Compute the percentage change between two balances.

    Args:
        previous_balance: Balance for the earlier period.
        current_balance: Balance for the later period.

    Returns:
        float: Percent change; negative values indicate a decline.
    """
    return calculate_percent_change(previous_balance, current_balance)


@_make_tool
def get_total_transactions_tool(account_name: str, year: int) -> float:
    """Return the aggregate *absolute* value of all transactions for an account/year.

    NOTE: This tool is *not required* for answering the target question but is
    provided for completeness.

    Args:
        account_name: Exact ledger account name.
        year: Fiscal year whose transactions should be aggregated.

    Returns:
        float: Sum of absolute transaction amounts (in millions of USD).
    """
    return get_total_transactions(account_name, year)


# ---------------------------------------------------------------------------
# Public list of tool objects expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_accounts_tool,
    get_account_id_by_name_tool,
    get_account_category_tool,
    get_beginning_balance_tool,
    calculate_percent_change_tool,
    get_total_transactions_tool,
]