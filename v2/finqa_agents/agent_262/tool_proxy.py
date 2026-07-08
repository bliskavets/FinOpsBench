from __future__ import annotations

"""Tool proxy module exposing the finance-domain tools to *smolagents*.

This file wraps the lower-level helpers implemented in *tools_augmented.py*
with the `@_make_tool` decorator so that they can be consumed by a
`smolagents.ToolCallingAgent`.  The list `TOOLS` is what `agent_runner.py`
imports and feeds to the agent.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_account_names as _get_account_names,
    get_account_id as _get_account_id,
    get_balance_usd_mn as _get_balance_usd_mn,
    get_category_id as _get_category_id,
    list_income_categories as _list_income_categories,
    get_income_amount as _get_income_amount,
    compute_simple_return as _compute_simple_return,
    format_percentage as _format_percentage,
    get_total_interest_income as _get_total_interest_income,
    get_random_account_balance as _get_random_account_balance,
)

# ---------------------------------------------------------------------------
# Core tools – required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def get_account_names() -> List[str]:
    """Return every account name stored in the finance database.

    Returns:
        list[str]: Human-readable names of all accounts.
    """

    return _get_account_names()


@_make_tool
def get_account_id(account_name: str) -> Optional[int]:
    """Resolve an account name to its numeric identifier.

    Args:
        account_name (str): Exact account name (e.g. "Investment Portfolio").

    Returns:
        Optional[int]: *account_id* if found, otherwise ``None``.
    """

    return _get_account_id(account_name)


@_make_tool
def get_balance_usd_mn(account_id: int, year: int) -> Optional[float]:
    """Fetch the year-end balance for a given account and fiscal year.

    Args:
        account_id (int): Numeric identifier of the account.
        year (int): Fiscal year (e.g. 2013).

    Returns:
        Optional[float]: Balance in **millions** of USD, or ``None`` if absent.
    """

    return _get_balance_usd_mn(account_id, year)


@_make_tool
def get_category_id(category_name: str) -> Optional[int]:
    """Resolve an income-category name to its numeric identifier.

    Args:
        category_name (str): Category label (e.g. "InterestIncome").

    Returns:
        Optional[int]: *category_id* or ``None`` if not present.
    """

    return _get_category_id(category_name)


@_make_tool
def list_income_categories() -> List[str]:
    """List every income-category name present in the database.

    Returns:
        list[str]: All category names (mostly distracting).
    """

    return _list_income_categories()


@_make_tool
def get_income_amount(account_id: int, category_id: int, year: int) -> Optional[float]:
    """Retrieve the income amount for the specified triple.

    Args:
        account_id (int): Numeric identifier of the account.
        category_id (int): Numeric identifier of the income category.
        year (int): Fiscal year (e.g. 2013).

    Returns:
        Optional[float]: Income in millions of USD or ``None`` if absent.
    """

    return _get_income_amount(account_id, category_id, year)


@_make_tool
def compute_simple_return(numerator: float, denominator: float, as_percentage: bool = False) -> float:
    """Compute a simple rate of return.

    Args:
        numerator (float): Amount earned (e.g. interest income).
        denominator (float): Amount invested (e.g. cash balance).
        as_percentage (bool, optional): If ``True`` multiply the result by 100.

    Returns:
        float: Return in decimal or percent form depending on *as_percentage*.
    """

    return _compute_simple_return(numerator, denominator, as_percentage=as_percentage)


@_make_tool
def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value (float): Numeric percentage (e.g. 1.5 for 1.5%).
        decimals (int, optional): Number of decimal places to include.

    Returns:
        str: Formatted percentage, e.g. "1.5%".
    """

    return _format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not strictly required
# ---------------------------------------------------------------------------


@_make_tool
def get_total_interest_income(year: int) -> float:
    """Company-wide aggregate of the *InterestIncome* category.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Total interest income across **all** accounts (millions USD).
    """

    return _get_total_interest_income(year)


@_make_tool
def get_random_account_balance(year: int) -> Tuple[str, float]:
    """Return a random account together with its balance (decoy).

    Args:
        year (int): Fiscal year.

    Returns:
        tuple[str, float]: Pair ``(account_name, balance_mn)``.
    """

    return _get_random_account_balance(year)


# ---------------------------------------------------------------------------
# Public list of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_account_names,
    get_account_id,
    get_balance_usd_mn,
    get_category_id,
    list_income_categories,
    get_income_amount,
    compute_simple_return,
    format_percentage,
    get_total_interest_income,
    get_random_account_balance,
]