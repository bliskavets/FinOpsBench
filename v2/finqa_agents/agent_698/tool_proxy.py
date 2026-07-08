from __future__ import annotations

"""Tool proxy file
~~~~~~~~~~~~~~~~~~~
Exports a list named ``TOOLS`` containing *smolagents*-compatible wrappers
around the domain-specific helper functions defined in ``tools_augmented.py``.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id_by_name,
    get_account_id_by_name,
    get_quarterly_expense,
    compute_total_from_quarters,
    calculate_percentage_change,
    list_companies,
    get_random_expense_samples,
)

###############################################################################
# Core tools (needed for the optimal solution path)
###############################################################################

@_make_tool
def get_company_id_by_name_tool(company_name: str) -> str:
    """Return the internal ``company_id`` (e.g. "UA") for a given company.

    Args:
        company_name: Full legal company name (case-sensitive).

    Returns:
        The short ticker-like company identifier stored in the DB.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def get_account_id_by_name_tool(account_name: str) -> str:
    """Return the internal ``account_id`` for a human-readable account name.

    Args:
        account_name: Descriptive SG&A account label (e.g. "Rent Expense (SG&A)").

    Returns:
        Compact account identifier (e.g. "RENT").
    """
    return get_account_id_by_name(account_name)


@_make_tool
def get_quarterly_expense_tool(company_id: str, account_id: str, fiscal_year: int) -> List[float]:
    """Fetch four quarterly expense figures (millions USD) for the key provided.

    Args:
        company_id: Short company identifier (e.g. "UA").
        account_id: Short account identifier (e.g. "RENT").
        fiscal_year: Four-digit fiscal year (e.g. 2016).

    Returns:
        List of four floats ordered Q1→Q4.
    """
    return get_quarterly_expense(company_id, account_id, fiscal_year)


@_make_tool
def compute_total_from_quarters_tool(quarterly_amounts: List[float]) -> float:
    """Aggregate four quarterly numbers into a single annual total.

    Args:
        quarterly_amounts: List of exactly four floats.

    Returns:
        Annual total rounded to two decimals.
    """
    return compute_total_from_quarters(quarterly_amounts)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute percentage change from ``old_value`` to ``new_value``.

    Args:
        old_value: Baseline amount (millions USD).
        new_value: Current amount (millions USD).

    Returns:
        Whole-number percent string with "%" (e.g. "31%").
    """
    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / exploratory tools (not required for optimal reasoning path)
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names contained in the dataset."""
    return list_companies()


@_make_tool
def get_random_expense_samples_tool(account_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Return random SG&A expense rows for the specified account.

    Args:
        account_id: Account identifier (e.g. "RENT").
        limit: Number of rows to sample (default 5).

    Returns:
        List of dictionaries with keys: company_id, fiscal_year, fiscal_quarter,
        amount_million.
    """
    return get_random_expense_samples(account_id, limit)

###############################################################################
# Public toolbox list expected by ``agent_runner.py``
###############################################################################

TOOLS = [
    get_company_id_by_name_tool,
    get_account_id_by_name_tool,
    get_quarterly_expense_tool,
    compute_total_from_quarters_tool,
    calculate_percentage_change_tool,
    list_companies_tool,
    get_random_expense_samples_tool,
]
