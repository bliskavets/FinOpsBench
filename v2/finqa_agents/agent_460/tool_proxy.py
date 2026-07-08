from __future__ import annotations

"""tool_proxy.py
A thin compatibility layer so that *smolagents* can work with the helper
functions implemented in `tools_augmented.py`.

Each helper is wrapped with the `@smolagents.tools.tool` decorator which
converts the plain Python callable into a `Tool` object that the
`ToolCallingAgent` knows how to invoke.  The decorated callables are then
collected in the `TOOLS` list which is imported by `agent_runner.py`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# Domain-specific helpers -----------------------------------------------------
import tools_augmented as _t

###############################################################################
#                             Tool wrappers                                   #
###############################################################################


@_make_tool
def list_all_gl_accounts_tool(account_type: Optional[str] = None) -> List[str]:
    """Return canonical general-ledger account names.

    Args:
        account_type (str, optional): Restrict results to the supplied account
            type such as "asset", "contra_asset", or "liability".  If *None*,
            no filtering is applied.

    Returns:
        list[str]: Alphabetically-sorted list of canonical account names.
    """
    return _t.list_all_gl_accounts(account_type)


@_make_tool
def get_aliases_for_account_tool(account_name: str) -> List[str]:
    """List all aliases / abbreviations for a canonical GL account name.

    Args:
        account_name (str): Canonical account name whose aliases should be
            returned.

    Returns:
        list[str]: Sorted list of alias strings.
    """
    return _t.get_aliases_for_account(account_name)


@_make_tool
def resolve_account_from_alias_tool(alias: str) -> str:
    """Resolve an alias back to its canonical account name.

    Args:
        alias (str): An alias such as "Acc. Depr & Amort.".

    Returns:
        str: Corresponding canonical account name.
    """
    return _t.resolve_account_from_alias(alias)


@_make_tool
def get_balance_for_year_tool(account_name: str, fiscal_year: int) -> int:
    """Fetch the period-end balance for a given account and fiscal year.

    Args:
        account_name (str): Canonical GL account name.
        fiscal_year (int): Four-digit fiscal year (e.g. 2005).

    Returns:
        int: Stored balance in thousands of USD (can be negative).
    """
    return _t.get_balance_for_year(account_name, fiscal_year)


@_make_tool
def compute_year_over_year_change_tool(account_name: str, newer_year: int, older_year: int) -> int:
    """Compute |balance(newer)| − |balance(older)| for the supplied account.

    For contra-asset accounts (e.g. accumulated depreciation) this equals the
    period expense.

    Args:
        account_name (str): Canonical GL account name.
        newer_year (int): More recent fiscal year.
        older_year (int): Earlier fiscal year to subtract.

    Returns:
        int: Absolute change in balance between the two years.
    """
    return _t.compute_year_over_year_change(account_name, newer_year, older_year)


@_make_tool
def list_years_with_data_tool(account_name: str) -> List[int]:
    """Return all fiscal years that have a stored balance for the account.

    Args:
        account_name (str): Canonical GL account name.

    Returns:
        list[int]: Sorted list of fiscal years.
    """
    return _t.list_years_with_data(account_name)


@_make_tool
def get_random_financial_glossary_term_tool() -> str:
    """Return a random finance glossary term (decoy / not required)."""
    return _t.get_random_financial_glossary_term()

###############################################################################
#                        List exported to the runner                          #
###############################################################################

TOOLS = [
    list_all_gl_accounts_tool,
    get_aliases_for_account_tool,
    resolve_account_from_alias_tool,
    get_balance_for_year_tool,
    compute_year_over_year_change_tool,
    list_years_with_data_tool,
    get_random_financial_glossary_term_tool,
]
