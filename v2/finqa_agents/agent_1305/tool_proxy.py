from __future__ import annotations

"""Proxy module that exposes the augmented finance-database helpers as
*smolagents*-compatible **tools**.

The `agent_runner.py` script imports `TOOLS` from this file and passes the
contained functions to a `ToolCallingAgent`.  Each helper from
`tools_augmented.py` is re-exported here via a thin wrapper decorated with
`@tool`, giving the LLM the ability to invoke them through JSON tool calls.
"""

from typing import Dict, List  # noqa: D401 – typings needed for signatures

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_fiscal_years,
    list_account_types,
    get_account_id,
    get_balance_by_account,
    get_balances_for_year,
    get_fx_rate,
    get_total_liabilities,
)

###############################################################################
#                               ── WRAPPERS ──                               #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:  # type: ignore[valid-type]
    """Return all fiscal years present in the synthetic data-set.

    Returns:
        List of integers such as ``[2012, 2013, 2014]``.
    """

    return list_fiscal_years()


@_make_tool
def list_account_types_tool() -> List[str]:  # type: ignore[valid-type]
    """Return the names of every account type recorded in the database.

    Returns:
        List of strings, e.g. ``["cash_and_cash_equivalents", "loans_receivable"]``.
    """

    return list_account_types()


@_make_tool
def get_account_id_tool(year: int, account_type_name: str) -> int:
    """Resolve the primary-key ``account_id`` for *year* + *account_type*.

    Args:
        year: Fiscal year (e.g. 2013).
        account_type_name: Name found in ``account_types.name``.

    Returns:
        Integer id of the matching row in ``accounts`` table.
    """

    return get_account_id(year, account_type_name)


@_make_tool
def get_balance_by_account_tool(account_id: int, balance_type: str = "ending") -> float:
    """Return the requested balance, in billions of USD, for an account.

    Args:
        account_id: Identifier from ``get_account_id``.
        balance_type: ``"ending"`` (default), ``"beginning"`` or ``"average"``.

    Returns:
        Float representing the balance in **billions** of dollars.
    """

    return get_balance_by_account(account_id, balance_type)


@_make_tool
def get_balances_for_year_tool(year: int, balance_type: str = "ending") -> Dict[str, float]:  # type: ignore[valid-type]
    """Return *all* balances for a given year.

    Args:
        year: Fiscal year to query.
        balance_type: ``"ending"`` (default), ``"beginning"`` or ``"average"``.

    Returns:
        Mapping ``{account_type_name: balance_bln}``.
    """

    return get_balances_for_year(year, balance_type)


###############################################################################
# Auxiliary / distraction tools – not required for the shortest answer path #
###############################################################################


@_make_tool
def get_fx_rate_tool(year: int, currency: str = "EUR") -> float:
    """Return the stored USD/FX rate from an auxiliary table.

    Args:
        year: Fiscal year.
        currency: ISO currency code (default ``"EUR"``).

    Returns:
        FX rate as float.
    """

    return get_fx_rate(year, currency)


@_make_tool
def get_total_liabilities_tool(year: int) -> float:
    """Return the *total liabilities* ending balance (decoy helper).

    Args:
        year: Fiscal year.

    Returns:
        Ending balance in billions of USD.
    """

    return get_total_liabilities(year)


###############################################################################
#                                   TOOLS                                    #
###############################################################################

TOOLS = [
    # Core tools
    list_fiscal_years_tool,
    list_account_types_tool,
    get_account_id_tool,
    get_balance_by_account_tool,
    get_balances_for_year_tool,
    # Distraction tools
    get_fx_rate_tool,
    get_total_liabilities_tool,
]
