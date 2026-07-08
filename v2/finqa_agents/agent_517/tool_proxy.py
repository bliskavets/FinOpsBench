from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the callable wrappers (decorated with ``@_make_tool``) that a
*smolagents* ``ToolCallingAgent`` can invoke. Each wrapper simply forwards
calls to the real implementations that live in *tools_augmented.py*.

Every wrapper’s doc-string follows the *Google* style used in the positive
example so that **smolagents** can parse argument / return-value metadata and
build the JSON schema required for tool calling.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain-logic callables
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_statement_date,
    list_payment_categories,
    list_years_for_payments,
    get_payment_amount,
    sum_numbers,
    # ‑- distractors -------------------------------------------------------
    random_payment,
    list_years_for_category_across_companies,
)

# ---------------------------------------------------------------------------
# Primary, task-relevant tools
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name present in the finance database.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """

    return list_companies()


@_make_tool
def get_statement_date_tool(company_name: str) -> str:
    """Return the most recent statement date for a company.

    Args:
        company_name: Exact name of the company whose statement date is
            requested.

    Returns:
        str: ISO-8601 formatted date string (YYYY-MM-DD). If the company has
        no statement on file, an empty string is returned.
    """

    return get_statement_date(company_name)


@_make_tool
def list_payment_categories_tool() -> List[str]:
    """Return all distinct payment categories stored in the database.

    Returns:
        List[str]: Every unique category name sorted alphabetically.
    """

    return list_payment_categories()


@_make_tool
def list_years_for_payments_tool(company_name: str, category_name: str) -> List[int]:
    """Return calendar years during which *company_name* recorded payments in *category_name*.

    Args:
        company_name: Name of the target company.
        category_name: Payment category of interest (e.g., "long_term_debt").

    Returns:
        List[int]: Sorted list of years (ascending). Empty list if none found.
    """

    return list_years_for_payments(company_name, category_name)


@_make_tool
def get_payment_amount_tool(company_name: str, category_name: str, year: int) -> int:
    """Return the payment amount (in thousands of USD) for a specific triple.

    Args:
        company_name: Name of the company.
        category_name: Payment category (e.g., "long_term_debt").
        year: Calendar year for which the amount is requested.

    Returns:
        int: Amount already expressed in *thousands* of US dollars. If no
        record exists, 0 is returned.
    """

    return get_payment_amount(company_name, category_name, year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: List of integers to be added together.

    Returns:
        int: The sum of the provided numbers.
    """

    return sum_numbers(numbers)

# ---------------------------------------------------------------------------
# Distractor / noise tools – included to mirror the full tool surface
# ---------------------------------------------------------------------------


@_make_tool
def random_payment_tool(company_name: str) -> Tuple[int, int]:
    """Return a random (year, amount_k) pair for *company_name*.

    Args:
        company_name: Company from which to select a random payment record.

    Returns:
        Tuple[int, int]: (year, amount_in_thousands). Purely a decoy helper.
    """

    return random_payment(company_name)


@_make_tool
def list_years_for_category_across_companies_tool(category_name: str) -> List[int]:
    """Return all years in which *any* company recorded payments in *category_name*.

    Args:
        category_name: Payment category across all companies.

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return list_years_for_category_across_companies(category_name)

# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_statement_date_tool,
    list_payment_categories_tool,
    list_years_for_payments_tool,
    get_payment_amount_tool,
    sum_numbers_tool,
    # ‑- distractors -------------------------------------------------------
    random_payment_tool,
    list_years_for_category_across_companies_tool,
]