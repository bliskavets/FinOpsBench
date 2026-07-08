from __future__ import annotations
"""tool_proxy.py
A *smolagents*-compatible wrapper that exposes every helper in
`tools_augmented.py` as a tool.  The only *logic* we add is a small amount of
input-normalisation for the two helpers that accept array parameters so that
poorly-formatted JSON coming from the LLM does not break the pipeline.

IMPORTANT:  The *smolagents* library parses the function **signature** *and*
its **docstring** to build an OpenAI-compatible JSON schema.  Each argument
present in the signature **must** have a corresponding entry in an "Args:" or
"Arguments:" section of the docstring.  Failing to do so raises a
`DocstringParsingException`.  The first version of this file omitted those
per-argument descriptions – this revision fixes that issue for every tool.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    find_companies_by_keyword,
    get_accounts_for_company,
    filter_accounts_by_type,
    get_balances_for_account,
    filter_payables,
    sum_amounts,
    # --- decoys -----------------------------------------------------------
    get_credit_facility_limits,
    list_all_account_types,
)

###############################################################################
#                               WRAPPER TOOLS                                #
###############################################################################


@_make_tool
def list_companies_tool() -> List[Tuple[int, str]]:
    """Return every company stored in the synthetic finance database.

    Args:
        None
    Returns:
        A list of tuples ``(company_id, company_name)`` sorted alphabetically
        by name.
    """

    return list_companies()


@_make_tool
def find_companies_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search *case-insensitively* for companies whose names contain *keyword*.

    Args:
        keyword: Sub-string to look for inside the company names.  Example:
            passing ``"Entergy"`` would return every company whose name
            includes that word.

    Returns:
        A list of matching tuples ``(company_id, company_name)`` ordered by
        name.
    """

    return find_companies_by_keyword(keyword)


@_make_tool
def get_accounts_for_company_tool(company_id: int) -> List[Tuple[int, str]]:
    """List all accounts maintained by one company.

    Args:
        company_id: Numeric identifier of the target company (the first column
            returned by ``list_companies_tool`` or ``find_companies_by_keyword_tool``).

    Returns:
        Tuples ``(account_id, account_name)`` sorted alphabetically by the
        account name.
    """

    return get_accounts_for_company(company_id)


# ---------------------------------------------------------------------------
# Tools with array-typed parameters – we massage the input so that the helper
# receives the canonical format even if the LLM sends loose JSON.
# ---------------------------------------------------------------------------

@_make_tool
def filter_accounts_by_type_tool(
    accounts: List[Dict[str, str]],
    account_keyword: str,
) -> List[Tuple[int, str]]:
    """Keep only the *accounts* whose names include *account_keyword*.

    Args:
        accounts: A list of dicts representing accounts.  Each dict is expected
            to carry the keys ``id`` and ``name`` **or** the positional keys
            ``"0"`` and ``"1"``.  Example: ``{"id": 1, "name": "money_pool"}``.
        account_keyword: Case-insensitive sub-string that must appear in the
            ``account_name`` field for a row to be kept (e.g. ``"money_pool"``).

    Returns:
        A list of tuples ``(account_id, account_name)`` containing only the rows
        that match the filter.
    """

    normalised: List[Tuple[int, str]] = []
    for entry in accounts:
        try:
            acc_id = int(entry.get("id") or entry.get("0"))
            acc_name = str(entry.get("name") or entry.get("1"))
            normalised.append((acc_id, acc_name))
        except Exception:
            # Silently drop ill-formed rows – safer for the agent.
            continue

    return filter_accounts_by_type(normalised, account_keyword)


@_make_tool
def get_balances_for_account_tool(
    account_id: int,
    start_year: int,
    end_year: int,
) -> List[Tuple[int, int]]:
    """Retrieve yearly balances for *one* account between two years (inclusive).

    Args:
        account_id: Identifier of the account of interest.
        start_year: The first fiscal year (inclusive), e.g. ``2015``.
        end_year:   The last fiscal year  (inclusive), e.g. ``2017``.

    Returns:
        A list of tuples ``(year, amount_thousands)`` ordered by year.  Negative
        amounts denote *payables* while positive amounts denote *receivables*.
    """

    return get_balances_for_account(account_id, start_year, end_year)


@_make_tool
def filter_payables_tool(balances: List[List[int]]) -> List[int]:
    """Select only the *payables* (negative amounts) and return their absolute values.

    Args:
        balances: A list where each element is either ``[year, amount]`` or a
            dict ``{"0": year, "1": amount}`` as produced by
            ``get_balances_for_account_tool``.

    Returns:
        A list of the *absolute* payable amounts (still expressed in thousands).
    """

    coerced: List[Tuple[int, int]] = []
    for item in balances:
        try:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                coerced.append((int(item[0]), int(item[1])))
            elif isinstance(item, dict):
                year = int(item.get("0") or item.get("year"))
                amt = int(item.get("1") or item.get("amount"))
                coerced.append((year, amt))
        except Exception:
            continue

    return filter_payables(coerced)


@_make_tool
def sum_amounts_tool(values: List[int]) -> int:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of integers to add together.

    Returns:
        The numerical sum of the supplied values.
    """

    return sum_amounts(values)


# ---------------------------------------------------------------------------
# Decoy / non-essential tools – provided to increase reasoning complexity.
# ---------------------------------------------------------------------------


@_make_tool
def get_credit_facility_limits_tool(company_id: int) -> List[Tuple[str, int]]:
    """Return credit-facility limits for a company (**decoy – not needed**).

    Args:
        company_id: Identifier of the company.

    Returns:
        Tuples ``(facility_name, limit_millions)``.
    """

    return get_credit_facility_limits(company_id)


@_make_tool
def list_all_account_types_tool() -> List[str]:
    """List every distinct account-type string present in the database (decoy).

    Args:
        None
    Returns:
        A list of unique account-type strings.
    """

    return list_all_account_types()


###############################################################################
#                             TOOLS EXPORT                                    #
###############################################################################

TOOLS = [
    list_companies_tool,
    find_companies_by_keyword_tool,
    get_accounts_for_company_tool,
    filter_accounts_by_type_tool,
    get_balances_for_account_tool,
    filter_payables_tool,
    sum_amounts_tool,
    # --- decoys -----------------------------------------------------------
    get_credit_facility_limits_tool,
    list_all_account_types_tool,
]
