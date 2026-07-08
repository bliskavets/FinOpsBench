from __future__ import annotations

"""tool_proxy.py
Expose the domain-specific helpers contained in tools_augmented.py as
smolagents-compatible tools.  Each wrapper is decorated with
`@smolagents.tools.tool` so that smolagents can introspect the function
signature *and* parse a Google-style docstring into a JSON schema.

The agent_runner.py script simply does:
    from tool_proxy import TOOLS
so we finish the module by exporting a list named ``TOOLS`` that contains the
wrapped callables in the order we want the agent to see them.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_accounts,
    get_balance_snapshot,
    list_snapshots_for_year,
    get_open_and_close_balances,
    compute_percentage_growth,
    format_percentage,
    get_total_cash_flow,  # decoy / optional
)

###############################################################################
# Wrapper functions – *all* arguments must be documented for smolagents        #
###############################################################################


@_make_tool
def search_accounts_tool(keyword: str) -> List[str]:
    """Return account names that contain *keyword*.

    Args:
        keyword: Case-insensitive substring to look for inside account names.

    Returns:
        A list of matching account names sorted alphabetically (case-insensitive).
    """

    return search_accounts(keyword)


@_make_tool
def get_balance_snapshot_tool(account_name: str, snapshot_date: str) -> float:
    """Retrieve the exact balance for an account on a specific date.

    Args:
        account_name: Exact name of the account as stored in the database.
        snapshot_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        The balance recorded for *account_name* on *snapshot_date*.
    """

    return get_balance_snapshot(account_name, snapshot_date)


@_make_tool
def list_snapshots_for_year_tool(account_name: str, year: int) -> List[Tuple[str, float]]:  # noqa: E501
    """List every balance snapshot for an account within a calendar year.

    Args:
        account_name: Exact name of the account to inspect.
        year: Four-digit calendar year (e.g., 2015).

    Returns:
        A list of tuples ``(date_iso_str, balance)`` sorted chronologically.
    """

    return list_snapshots_for_year(account_name, year)


@_make_tool
def get_open_and_close_balances_tool(account_name: str, year: int) -> Tuple[float, float]:
    """Convenience wrapper returning opening and closing balances.

    Args:
        account_name: Exact name of the account.
        year: Four-digit year whose Jan-01 and Dec-31 balances are requested.

    Returns:
        A tuple ``(opening_balance, closing_balance)`` for the specified year.
    """

    return get_open_and_close_balances(account_name, year)


@_make_tool
def compute_percentage_growth_tool(start_balance: float, end_balance: float) -> float:
    """Compute percentage growth between two balances.

    Args:
        start_balance: Beginning-of-period balance.
        end_balance: End-of-period balance.

    Returns:
        Growth expressed as a raw percentage (e.g., 7.1 represents 7.1 %).
    """

    return compute_percentage_growth(start_balance, end_balance)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a raw percentage value as a string.

    Args:
        value: Raw percentage value, e.g. ``7.0866``.
        decimals: Number of decimal places to include in the output string.

    Returns:
        A human-readable percentage such as ``"7.1%"``.
    """

    return format_percentage(value, decimals=decimals)


###############################################################################
# Optional / distraction tool – not required for the optimal reasoning path   #
###############################################################################


@_make_tool
def get_total_cash_flow_tool(account_name: str, year: int) -> float:
    """Sum all cash-flow events for an account in a given year.

    Args:
        account_name: Name of the account whose cash flows should be summed.
        year: Calendar year of interest.

    Returns:
        Total net cash flow (positive = net inflow, negative = net outflow).
    """

    return get_total_cash_flow(account_name, year)


###############################################################################
# Public list of tool callables consumed by agent_runner.py                   #
###############################################################################

TOOLS = [
    search_accounts_tool,
    get_balance_snapshot_tool,
    list_snapshots_for_year_tool,
    get_open_and_close_balances_tool,
    compute_percentage_growth_tool,
    format_percentage_tool,
    get_total_cash_flow_tool,  # decoy
]
