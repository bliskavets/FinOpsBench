from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Creates the list **TOOLS** expected by *agent_runner.py* by wrapping the
finance-domain helper functions defined in *tools_augmented.py* with the
`@_make_tool` decorator from HuggingFace’s **smolagents** package.

IMPORTANT:  The decorator validates Google-style docstrings.  Therefore **every
argument and the return value are explicitly documented** for each wrapped
function; otherwise the library raises a `DocstringParsingException` (the error
observed in the previous run).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id,
    get_fiscal_year_id,
    list_debt_item_descriptions,
    get_debt_item_id,
    get_debt_amount,
    calculate_percentage,
    get_total_debt_for_company_year,
)

###############################################################################
# Wrapper functions                                                            #
###############################################################################

@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the database *company_id* associated with **company_name**.

    Args:
        company_name: Exact or case-insensitive company name (e.g.,
            "Kinder Morgan").
    Returns:
        The integer identifier used by the database for the supplied company.
    """

    return get_company_id(company_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the database *fiscal_year_id* corresponding to **year**.

    Args:
        year: Calendar year that maps to the fiscal period (e.g., 2013).
    Returns:
        Integer identifier for the requested fiscal year.
    """

    return get_fiscal_year_id(year)


@_make_tool
def list_debt_item_descriptions_tool(company_id: int, fiscal_year_id: int) -> List[str]:
    """List every debt-item description recorded for a company/year pair.

    Args:
        company_id: Internal id obtained with *get_company_id*.
        fiscal_year_id: Internal id obtained with *get_fiscal_year_id*.
    Returns:
        Alphabetically sorted list of description strings.
    """

    return list_debt_item_descriptions(company_id, fiscal_year_id)


@_make_tool
def get_debt_item_id_tool(
    company_id: int,
    fiscal_year_id: int,
    description_keyword: str,
) -> int:
    """Return the *debt_item_id* whose description contains **description_keyword**.

    Args:
        company_id: Internal company identifier.
        fiscal_year_id: Internal fiscal-year identifier.
        description_keyword: Case-insensitive substring to match inside the
            debt-item description (e.g., "current maturities").
    Returns:
        The integer *debt_item_id* of the first matching row.
    """

    return get_debt_item_id(company_id, fiscal_year_id, description_keyword)


@_make_tool
def get_debt_amount_tool(debt_item_id: int, column_index: int = 1) -> float:
    """Return the numerical amount (USD millions) for a debt item & column.

    Args:
        debt_item_id: Identifier obtained from *get_debt_item_id*.
        column_index: Which table column to read — 1 (default) or 2.
    Returns:
        Debt amount expressed in millions of USD (may be negative).
    """

    return get_debt_amount(debt_item_id, column_index)


@_make_tool
def calculate_percentage_tool(
    numerator: float,
    denominator: float,
    decimal_places: int = 1,
) -> str:
    """Compute **numerator ÷ denominator** as a truncated percentage string.

    Args:
        numerator: Value in the numerator.
        denominator: Value in the denominator (must be non-zero).
        decimal_places: Number of decimal places to keep (default = 1).
    Returns:
        Formatted percentage string, e.g., "-12.2%".
    """

    return calculate_percentage(numerator, denominator, decimal_places)


@_make_tool
def get_total_debt_for_company_year_tool(
    company_name: str,
    year: int,
    column_index: int = 1,
) -> float:
    """Return the aggregate debt amount for **company_name** in **year**.

    NOTE: This is a distractor tool and is *not* required for the optimal
    reasoning path. It is still exposed to accurately mirror the full
    toolset.

    Args:
        company_name: Name of the company (e.g., "Kinder Morgan").
        year: Four-digit fiscal year (e.g., 2013).
        column_index: Column to sum — 1 (default) or 2.
    Returns:
        Sum of all debt amounts (in millions USD) that meet the filters.
    """

    return get_total_debt_for_company_year(company_name, year, column_index)

###############################################################################
# Public constant consumed by *agent_runner.py*                                #
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_fiscal_year_id_tool,
    list_debt_item_descriptions_tool,
    get_debt_item_id_tool,
    get_debt_amount_tool,
    calculate_percentage_tool,
    get_total_debt_for_company_year_tool,  # included even though optional
]