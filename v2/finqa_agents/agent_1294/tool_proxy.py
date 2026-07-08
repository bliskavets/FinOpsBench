from __future__ import annotations

"""tool_proxy.py
Expose the set of database-access helpers from *tools_augmented.py* as
smolagents-compatible Tool objects so that `agent_runner.py` can import a
single TOOLS list and pass it to the LLM agent.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# Low-level helper functions that do the real work -------------------------
from tools_augmented import (
    list_fiscal_years,
    list_balance_categories,
    get_category_code_by_keyword,
    get_balance,
    list_balances_for_category,
    list_tax_audit_events,
    compute_average,
)

###############################################################################
# Wrap each helper with the @_make_tool decorator
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return **all** fiscal years present in the accounting database.

    Args:
    Returns:
        A list of fiscal‐year integers (e.g. ``[2008, 2009, 2010, …]``).
    """

    return list_fiscal_years()


@_make_tool
def list_balance_categories_tool() -> List[Tuple[str, str]]:
    """Return every balance-category *code* together with its description.

    Args:
    Returns:
        A list like ``[("BB", "Beginning Balance"), ("EB", "Ending Balance"), …]``.
    """

    return list_balance_categories()


@_make_tool
def get_category_code_by_keyword_tool(description_keyword: str) -> str:
    """Find the first category description containing *description_keyword* (case-insensitive).

    Args:
        description_keyword: Substring to search for, e.g. "Ending Balance".
    Returns:
        The matching category code such as ``"EB"``.
    """

    return get_category_code_by_keyword(description_keyword)


@_make_tool
def get_balance_tool(year: int, category_code: str) -> float:
    """Return the balance (in millions) for the given fiscal *year* and *category_code*.

    Args:
        year: Fiscal year (e.g. 2009).
        category_code: Balance-category code (e.g. "EB").
    Returns:
        Numeric balance expressed in millions of USD.
    """

    return get_balance(year, category_code)


@_make_tool
def list_balances_for_category_tool(category_code: str) -> Dict[int, float]:
    """Return a mapping ``{year → amount}`` for the supplied *category_code*.

    Args:
        category_code: Balance-category code.
    Returns:
        Dictionary keyed by fiscal year with amounts in millions of USD.
    """

    return list_balances_for_category(category_code)


@_make_tool
def list_tax_audit_events_tool(year: int) -> List[Tuple[str, float]]:
    """Return tax-audit events recorded for the specified *year*.

    Args:
        year: Fiscal year to query.
    Returns:
        A list of ``(event_type, impact)`` tuples (purely informational).
    """

    return list_tax_audit_events(year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values* rounded to one decimal place.

    Args:
        values: Sequence of numeric amounts.
    Returns:
        Mean of the supplied values rounded to one decimal.
    """

    return compute_average(values)


###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_balance_categories_tool,
    get_category_code_by_keyword_tool,
    get_balance_tool,
    list_balances_for_category_tool,
    list_tax_audit_events_tool,
    compute_average_tool,
]
