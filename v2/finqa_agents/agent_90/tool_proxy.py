from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions from *tools_augmented.py* as
`smolagents` Tool objects.

The *@_make_tool* decorator converts an ordinary Python callable into a
`smolagents.Tool` instance.  The decorator requires that **every** function
parameter documented in the type hints is also documented in the docstring; if
any parameter is missing, `smolagents` will raise a
`DocstringParsingException`.  Therefore every wrapper below follows the Google
style docstring convention and lists *Args* and *Returns* sections in full.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

import tools_augmented as _t

###############################################################################
# Core tools (needed to solve the task)                                       #
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[Dict[str, Any]]:
    """Find companies whose name contains *keyword* (case-insensitive).

    Args:
        keyword: A case-insensitive substring to look for within company names.

    Returns:
        A list of dictionaries, each containing the keys ``company_id`` and
        ``name``.
    """

    return _t.search_companies(keyword)


@_make_tool
def get_company_accounts_tool(
    company_id: int, account_type: Optional[str] | None = None
) -> List[Dict[str, Any]]:
    """List accounts that belong to *company_id*.

    Args:
        company_id: The numeric identifier of the company whose accounts are to
            be listed.
        account_type: Optional filter (e.g. ``"Money Pool"``).  When *None* all
            account types are returned.

    Returns:
        A list of account dictionaries.  Each dictionary includes the keys
        ``account_id``, ``account_type``, ``code`` and ``description``.
    """

    return _t.get_company_accounts(company_id, account_type)


@_make_tool
def list_money_pool_account_ids_tool(company_id: int) -> List[int]:
    """Return the money-pool account IDs for *company_id*.

    Args:
        company_id: Numeric identifier of the company of interest.

    Returns:
        A list of integer ``account_id`` values.  The list may be empty if the
        company has no money-pool accounts.
    """

    return _t.list_money_pool_account_ids(company_id)


@_make_tool
def get_account_yearly_balance_tool(account_id: int, year: int) -> int:
    """Retrieve the receivable balance for an account in a given year.

    Args:
        account_id: Unique identifier of the account.
        year: Four-digit fiscal year (e.g. ``2016``).

    Returns:
        The receivable balance *in thousands of dollars* for the specified
        account and year.
    """

    return _t.get_account_yearly_balance(account_id, year)


@_make_tool
def get_account_balances_range_tool(
    account_id: int, start_year: int, end_year: int
) -> Dict[int, int]:
    """Return balances for a consecutive range of years.

    Args:
        account_id: Unique identifier of the account.
        start_year: Inclusive start of the fiscal-year range.
        end_year: Inclusive end of the fiscal-year range.

    Returns:
        A mapping ``year → amount_thousands`` for every year present between
        *start_year* and *end_year* (inclusive).  Missing years are omitted.
    """

    return _t.get_account_balances_range(account_id, start_year, end_year)


@_make_tool
def compute_year_over_year_change_tool(
    account_id: int, base_year: int, compare_year: int
) -> int:
    """Compute the change in balance between two years for *account_id*.

    Args:
        account_id: Unique identifier of the account.
        base_year: The earlier year (subtrahend).
        compare_year: The later year (minuend).

    Returns:
        ``compare_year_balance − base_year_balance`` (in thousands of dollars).
        A negative result indicates a decrease.
    """

    return _t.compute_year_over_year_change(account_id, base_year, compare_year)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_credit_facility_outstanding_tool(company_id: int, year: int) -> int:
    """Return outstanding credit-facility balance for a company in *year*.

    Args:
        company_id: Numeric identifier of the company.
        year: Four-digit fiscal year.

    Returns:
        Outstanding balance (in thousands of dollars).  If no entry exists,
        ``0`` is returned.
    """

    return _t.get_credit_facility_outstanding(company_id, year)


@_make_tool
def list_all_account_types_tool() -> List[str]:
    """Return every distinct ``account_type`` present in the database.

    Returns:
        A sorted list of unique account-type strings.
    """

    return _t.list_all_account_types()

###############################################################################
# The list that *agent_runner.py* expects                                     #
###############################################################################

TOOLS = [
    search_companies_tool,
    get_company_accounts_tool,
    list_money_pool_account_ids_tool,
    get_account_yearly_balance_tool,
    get_account_balances_range_tool,
    compute_year_over_year_change_tool,
    get_credit_facility_outstanding_tool,
    list_all_account_types_tool,
]
