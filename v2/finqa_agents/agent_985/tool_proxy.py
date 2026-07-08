from __future__ import annotations

"""
tool_proxy.py
-------------
This module exposes exactly the same high-level helpers that live in
``tools_augmented.py`` but wraps every one of them with the smolagents
``@tool`` decorator so that the LLM-driven agent instantiated in
``agent_runner.py`` can discover and invoke them.

Only *thin* wrappers are created – no additional logic is added.  The sole
purpose is to satisfy the import of ``TOOLS`` inside *agent_runner.py*.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Underlying business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_balance_sheet_accounts,
    get_account_id,
    get_yearly_balance_billion,
    calculate_ratio,
    get_quarterly_balances,
    get_hybrid_instrument_difference,
)

###############################################################################
#                            TOOL WRAPPERS                                    #
###############################################################################

@_make_tool
def list_balance_sheet_accounts_tool(category: Optional[str] = None) -> List[str]:
    """Return the names of balance-sheet accounts.

    Args:
        category: Optional top-level bucket – one of ``"Assets"``,
            ``"Liabilities"``, or ``"Equity"``.  If *None*, all accounts are
            returned.
    Returns:
        A list of account names (strings).
    """
    return list_balance_sheet_accounts(category)


@_make_tool
def get_account_id_tool(account_name: str) -> int:  # type: ignore[override]
    """Translate a human-readable *account_name* into its internal ID.

    Args:
        account_name: Exact account descriptor, e.g. ``"Mortgage Servicing Rights"``.
    Returns:
        Numeric identifier used by the database layer.
    """
    return get_account_id(account_name)


@_make_tool
def get_yearly_balance_billion_tool(account_id: int, year: int) -> float:  # type: ignore[override]
    """Fetch the year-end balance in **billions** of USD.

    Args:
        account_id: Integer obtained via ``get_account_id_tool``.
        year: Fiscal year of interest (e.g. ``2008``).
    Returns:
        Balance expressed in billions of US dollars.
    """
    return get_yearly_balance_billion(account_id, year)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:  # type: ignore[override]
    """Divide *numerator* by *denominator* and round to two decimals.

    Args:
        numerator: Value appearing on the top of the fraction.
        denominator: Value appearing on the bottom of the fraction.
    Returns:
        The computed ratio rounded to two decimal places.
    """
    return calculate_ratio(numerator, denominator)


# ----------------------- Supplementary / distraction ------------------------

@_make_tool
def get_quarterly_balances_tool(account_id: int, year: int) -> List[Tuple[int, float]]:  # type: ignore[override]
    """Return quarterly balances for the specified account (mostly a decoy).

    Args:
        account_id: Integer account identifier.
        year: Fiscal year (e.g. 2007).
    Returns:
        A list of ``(quarter, amount_billion)`` tuples.
    """
    return get_quarterly_balances(account_id, year)


@_make_tool
def get_hybrid_instrument_difference_tool(year: int) -> float:  # type: ignore[override]
    """Difference between unpaid principal and fair value for hybrid instruments.

    Args:
        year: Fiscal year (e.g. 2008).
    Returns:
        Difference (unpaid_principal − fair_value) in billions of USD.
    """
    return get_hybrid_instrument_difference(year)


# ---------------------------------------------------------------------------
# Export list expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_balance_sheet_accounts_tool,
    get_account_id_tool,
    get_yearly_balance_billion_tool,
    calculate_ratio_tool,
    get_quarterly_balances_tool,
    get_hybrid_instrument_difference_tool,
]
