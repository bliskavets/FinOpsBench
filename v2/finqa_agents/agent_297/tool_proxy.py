from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public shim that exposes the *exact* helper functions from ``tools_augmented``
as fully-fledged *smolagents* tools.  Every wrapper is decorated with
``@smolagents.tools.tool`` (imported here as ``_make_tool``) so that
*smolagents* can auto-generate JSON schemas from the doc-strings and type
hints.

IMPORTANT:  *smolagents* **requires** Google-style doc-strings that enumerate
all parameters under an "Args:" section **and** document the return value
under "Returns:".  The previous version missed some of these details which
caused schema-generation to fail.  This file rectifies that by adding
complete doc-strings for every wrapper.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    get_company_id,
    list_debt_categories,
    get_category_id,
    get_debt_records,
    get_debt_amount,
    get_top_n_debt_for_company_category,
    calculate_percent_higher,
    format_percent,
    get_average_debt_for_company,
    get_total_debt_by_year,
    get_random_financial_quote,
)

###############################################################################
# Primitive lookup helpers                                                    #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name present in the database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a *company_name* into its surrogate database ID.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        The integer surrogate ID, or ``None`` when *company_name* is not
        present in the table.
    """

    return get_company_id(company_name)


@_make_tool
def list_debt_categories_tool() -> List[str]:
    """Return all debt-category descriptions in the database.

    Returns:
        A list of category description strings sorted alphabetically.
    """

    return list_debt_categories()


@_make_tool
def get_category_id_tool(description: str) -> Optional[int]:
    """Return the surrogate ID for a debt-category *description*.

    Args:
        description: Textual description of the debt category (e.g.
            ``"Long-term Maturity"``).

    Returns:
        The integer category ID, or ``None`` if *description* is absent.
    """

    return get_category_id(description)

###############################################################################
# Record-level accessors                                                      #
###############################################################################


@_make_tool
def get_debt_records_tool(
    company_id: int,
    category_id: int,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[Tuple[int, int]]:
    """Return ``(year, amount_thousands)`` tuples for a slice of debt records.

    Args:
        company_id: Surrogate ID of the company (see ``get_company_id_tool``).
        category_id: Surrogate ID of the debt category.
        start_year: Optional inclusive lower bound for *fiscal_year*.
        end_year:   Optional inclusive upper bound for *fiscal_year*.

    Returns:
        A list of tuples ``(year, amount_thousands)`` ordered by *year*.
    """

    return get_debt_records(company_id, category_id, start_year, end_year)


@_make_tool
def get_debt_amount_tool(
    company_id: int,
    category_id: int,
    fiscal_year: int,
) -> Optional[int]:
    """Return the debt amount for one (company, category, year) triple.

    Args:
        company_id: Surrogate company ID.
        category_id: Surrogate category ID.
        fiscal_year: Four-digit fiscal year to query.

    Returns:
        The amount (in **thousands of dollars**) or ``None`` when not found.
    """

    return get_debt_amount(company_id, category_id, fiscal_year)

###############################################################################
# Higher-level analytical helpers                                             #
###############################################################################


@_make_tool
def get_top_n_debt_for_company_category_tool(
    company_name: str,
    category_description: str,
    n: int = 2,
) -> List[Tuple[int, int]]:
    """Return the *n* years with the highest debt for a company / category.

    Args:
        company_name: Name of the company (e.g., ``"Entergy"``).
        category_description: Debt-category description (e.g., ``"Long-term Maturity"``).
        n: Number of top rows to return (default ``2``).

    Returns:
        A list of tuples ``(year, amount_thousands)`` ordered from the largest
        amount downward.  Returns an empty list when no data match.
    """

    return get_top_n_debt_for_company_category(company_name, category_description, n)


@_make_tool
def calculate_percent_higher_tool(
    bigger: int,
    smaller: int,
    round_result: bool = True,
) -> float:
    """Compute how many percent *bigger* exceeds *smaller*.

    Args:
        bigger: The larger numeric value.
        smaller: The smaller numeric value (must be non-zero).
        round_result: When ``True`` (default) round to the nearest whole percent.

    Returns:
        The percentage difference.  May be an integer-valued float when
        *round_result* is ``True``.
    """

    return calculate_percent_higher(bigger, smaller, round_result)


@_make_tool
def format_percent_tool(value: float) -> str:
    """Format a numeric percentage and append a trailing '%'.

    Args:
        value: Numeric percentage value (e.g., ``304`` or ``304.0``).

    Returns:
        Human-readable string such as ``"304%"``.
    """

    return format_percent(value)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def get_average_debt_for_company_tool(
    company_name: str,
    category_description: Optional[str] = None,
) -> Optional[float]:
    """Average debt amount for *company_name* (optionally per category).

    Args:
        company_name: Name of the company.
        category_description: When provided, restrict the average to this debt
            category; otherwise all categories are included.

    Returns:
        The average debt in thousands of dollars, or ``None`` if unavailable.
    """

    return get_average_debt_for_company(company_name, category_description)


@_make_tool
def get_total_debt_by_year_tool(company_name: str, fiscal_year: int) -> Optional[int]:
    """Return the **total** debt (all categories) for one company & year.

    Args:
        company_name: Name of the company.
        fiscal_year: 4-digit fiscal year.

    Returns:
        The summed debt amount (thousands of dollars) or ``None`` if absent.
    """

    return get_total_debt_by_year(company_name, fiscal_year)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random inspirational finance quote (pure distraction).

    Returns:
        A single-line quote string.
    """

    return get_random_financial_quote()

###############################################################################
# Public export for agent_runner.py                                           #
###############################################################################

TOOLS = [
    # core helpers
    list_companies_tool,
    get_company_id_tool,
    list_debt_categories_tool,
    get_category_id_tool,
    get_debt_records_tool,
    get_debt_amount_tool,
    get_top_n_debt_for_company_category_tool,
    calculate_percent_higher_tool,
    format_percent_tool,
    # optional / noise helpers
    get_average_debt_for_company_tool,
    get_total_debt_by_year_tool,
    get_random_financial_quote_tool,
]
