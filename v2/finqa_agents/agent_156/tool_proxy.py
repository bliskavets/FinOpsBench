from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every helper in *tools_augmented.py* as a smolagents compatible tool.

The @_make_tool decorator introspects the wrapped function’s **signature and
its docstring** to produce the JSON schema that the *smolagents* agent relies
on when deciding which tool to call and with what arguments.

➡️  IMPORTANT:  *Every* parameter that appears in the function signature **must
    be documented inside the `Args:` section of the docstring**, otherwise the
    decorator raises a `DocstringParsingException`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_financial_categories,
    get_category_id,
    get_quarterly_amounts,
    aggregate_annual_total,
    calculate_percentage_growth,
    get_random_revenue_fact,
)

# ---------------------------------------------------------------------------
# Thin wrapper functions – *all* parameters documented for smolagents
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the list of all company names available in the database.

    Args:
        None
    Returns:
        List[str]: A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* into its internal numeric identifier.

    Args:
        company_name: The exact company name as stored in the DB
            (e.g., "Schlumberger").
    Returns:
        int: Internal integer identifier for the requested company.
    """

    return get_company_id(company_name)


@_make_tool
def list_financial_categories_tool() -> List[str]:
    """Return all financial metric names that exist in the database.

    Args:
        None
    Returns:
        List[str]: A list of metric names (e.g., "Interest Expense").
    """

    return list_financial_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Convert *category_name* (e.g., "Interest Expense") to its numeric ID.

    Args:
        category_name: The exact metric name whose internal ID is needed.
    Returns:
        int: Internal identifier for the specified financial category.
    """

    return get_category_id(category_name)


@_make_tool
def get_quarterly_amounts_tool(company_id: int, category_id: int, year: int) -> List[float]:
    """Fetch the four quarterly amounts (in millions) for a given key triple.

    Args:
        company_id: Numeric identifier of the company.
        category_id: Numeric identifier of the financial metric.
        year: Four-digit fiscal year (e.g., 2011).
    Returns:
        List[float]: Exactly four numbers ordered as [Q1, Q2, Q3, Q4].
    """

    return get_quarterly_amounts(company_id, category_id, year)


@_make_tool
def aggregate_annual_total_tool(quarterly_amounts: List[float]) -> float:
    """Sum a list of quarterly numbers into an annual total (in millions).

    Args:
        quarterly_amounts: A list of four quarterly figures in millions.
    Returns:
        float: Annual total calculated as the sum of the list.
    """

    return aggregate_annual_total(quarterly_amounts)


@_make_tool
def calculate_percentage_growth_tool(start_amount: float, end_amount: float) -> str:
    """Compute the percentage growth from *start_amount* to *end_amount*.

    Args:
        start_amount: Beginning amount (denominator) in millions.
        end_amount:   Ending amount (numerator) in millions.
    Returns:
        str: Growth expressed as a whole-number percentage with a "%" suffix
            (e.g., "44%").
    """

    return calculate_percentage_growth(start_amount, end_amount)


@_make_tool
def get_random_revenue_fact_tool(year: int) -> str:
    """Return a (mostly irrelevant) random revenue-related fact for *year*.

    Args:
        year: Four-digit year for which to retrieve the random fact.
    Returns:
        str: A human-readable sentence about revenue trends.
    """

    return get_random_revenue_fact(year)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_financial_categories_tool,
    get_category_id_tool,
    get_quarterly_amounts_tool,
    aggregate_annual_total_tool,
    calculate_percentage_growth_tool,
    get_random_revenue_fact_tool,
]