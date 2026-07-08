from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that turns the helper functions defined in
``tools_augmented.py`` into *smolagents*-compatible tools.  Each helper is
wrapped with the ``@tool`` decorator so that the LLM can discover and invoke
it at run-time.

The public export of this module is the ``TOOLS`` list – exactly the object
imported by ``agent_runner.py`` – which contains the decorated callables in the
order we wish to expose them.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_allowance_type_codes,
    get_type_id,
    list_fiscal_years_for_type,
    get_allowance_balance,
    compute_average,
    get_total_revenue,
    get_total_expense,
    search_allowance_types_by_keyword,
)

###############################################################################
# Core tools required for solving the target task
###############################################################################


@_make_tool
def list_allowance_type_codes_tool() -> List[str]:
    """Return every allowance category code present in the finance database."""

    return list_allowance_type_codes()


@_make_tool
def get_type_id_tool(code: str) -> int:
    """Return the numeric identifier for an allowance *code*.

    Args:
        code: Human-readable allowance code (e.g. "BAD_DEBT").

    Returns:
        Internal integer id corresponding to *code*.
    """

    return get_type_id(code)


@_make_tool
def list_fiscal_years_for_type_tool(type_id: int, descending: bool = True) -> List[int]:
    """List fiscal years that have data for the specified allowance *type_id*.

    Args:
        type_id: Numeric id of the allowance category.
        descending: When *True* (default) the years are sorted most-recent first.

    Returns:
        A list of fiscal-year integers.
    """

    return list_fiscal_years_for_type(type_id, descending=descending)


@_make_tool
def get_allowance_balance_tool(type_id: int, year: int) -> int:
    """Return the year-end allowance balance for *type_id* and *year*.

    Args:
        type_id: Numeric id of the allowance category.
        year: Fiscal year of interest (e.g. 2012).

    Returns:
        Balance in *thousands* of U.S. dollars as of 31-Dec of that year.
    """

    return get_allowance_balance(type_id, year)


@_make_tool
def compute_average_tool(values: List[int]) -> int:
    """Compute the arithmetic mean of *values* and round to the nearest int.

    Args:
        values: List of integer numbers.

    Returns:
        Average of *values*, rounded to the nearest whole number.
    """

    return compute_average(values)

###############################################################################
# Supplementary / distraction tools – *not required* for the optimal plan
###############################################################################


@_make_tool
def get_total_revenue_tool(year: int) -> int:
    """Return total revenue (in millions USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Company revenue expressed in millions of U.S. dollars.
    """

    return get_total_revenue(year)


@_make_tool
def get_total_expense_tool(year: int) -> int:
    """Return total expense (in millions USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Company expense expressed in millions of U.S. dollars.
    """

    return get_total_expense(year)


@_make_tool
def search_allowance_types_by_keyword_tool(keyword: str) -> List[Dict[str, Any]]:
    """Search allowance types whose *description* contains *keyword*.

    Args:
        keyword: Sub-string to search for in the description field.

    Returns:
        List of dicts with keys ``id`` and ``code`` matching the search term.
    """

    rows = search_allowance_types_by_keyword(keyword)
    return [{"id": rid, "code": code} for rid, code in rows]

###############################################################################
# Public export – the list imported by agent_runner.py
###############################################################################

TOOLS = [
    list_allowance_type_codes_tool,
    get_type_id_tool,
    list_fiscal_years_for_type_tool,
    get_allowance_balance_tool,
    compute_average_tool,
    get_total_revenue_tool,      # distraction
    get_total_expense_tool,      # distraction
    search_allowance_types_by_keyword_tool,  # distraction
]
