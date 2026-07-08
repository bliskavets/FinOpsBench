from __future__ import annotations

"""tool_proxy.py – exposes the public finance-DB helpers as *smolagents* tools.

The agent_runner.py script expects a module-level variable called ``TOOLS`` that
is a list of *callable* tool objects produced via the ``@_make_tool`` decorator
from the *smolagents* package.  We therefore wrap each public helper defined in
``tools_augmented.py`` with a thin, fully-documented wrapper so smolagents can
infer the JSON schema for every function signature.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_fiscal_years,
    list_obligation_categories,
    get_obligation_amount,
    get_total_obligations,
    get_core_obligation_categories,
    list_company_obligations,
    calculate_percentage_of_category,
    get_currency_rate,
)

###############################################################################
#                             T O O L   W R A P P E R S                      #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the list of company names stored in the database.

    Returns:
        List[str]: Company names ordered alphabetically.
    """

    return list_companies()


@_make_tool
def list_fiscal_years_tool(company: str) -> List[int]:
    """Return calendar years for which *company* has obligations recorded.

    Args:
        company (str): Exact company name as returned by ``list_companies_tool``.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2008, 2009, 2010]``).
    """

    return list_fiscal_years(company)


@_make_tool
def list_obligation_categories_tool(company: str, core_only: bool = True) -> List[str]:
    """Return obligation categories present for *company*.

    Args:
        company (str): Company name.
        core_only (bool, optional): When **True** (default) return only the
            categories flagged as *core*; when **False** return all categories.

    Returns:
        List[str]: Category names.
    """

    return list_obligation_categories(company, core_only=core_only)


@_make_tool
def get_obligation_amount_tool(company: str, year: int, category: str) -> float:
    """Return the dollar amount (in millions) for a given triple.

    Args:
        company (str): Company name.
        year (int): Calendar year (*9999* corresponds to the "thereafter" bucket).
        category (str): Obligation category name.

    Returns:
        float: Amount in millions of USD.
    """

    return get_obligation_amount(company, year, category)


@_make_tool
def get_total_obligations_tool(company: str, year: int) -> float:
    """Return the *total* contractual obligations for *company* / *year*.

    Args:
        company (str): Company name.
        year (int): Calendar year.

    Returns:
        float: Total contractual obligations (in millions of USD).
    """

    return get_total_obligations(company, year)


@_make_tool
def get_core_obligation_categories_tool() -> List[str]:
    """Return the list of categories flagged as *core* in the schema.

    Returns:
        List[str]: Core obligation category names.
    """

    return get_core_obligation_categories()


@_make_tool
def list_company_obligations_tool(company: str, year: int, core_only: bool = True) -> Dict[str, float]:
    """Return a mapping *category → amount* for *company* / *year*.

    Args:
        company (str): Company name.
        year (int): Calendar year.
        core_only (bool, optional): If **True** (default) include only core
            categories; when **False** include all.

    Returns:
        Dict[str, float]: Mapping from category to amount (millions USD).
    """

    return list_company_obligations(company, year, core_only=core_only)


@_make_tool
def calculate_percentage_of_category_tool(company: str, year: int, category: str) -> float:
    """Calculate the percent share of *category* within total obligations.

    Args:
        company (str): Company name.
        year (int): Calendar year.
        category (str): Obligation category whose share is calculated.

    Returns:
        float: Unrounded percentage (e.g. ``76.0``).
    """

    return calculate_percentage_of_category(company, year, category)


@_make_tool
def get_currency_rate_tool(code: str) -> float:
    """Return the USD exchange rate for the given ISO currency *code*.

    Args:
        code (str): ISO-4217 currency code (e.g. ``"EUR"``).

    Returns:
        float: USD per unit of the specified currency.
    """

    return get_currency_rate(code)


###############################################################################
# Public list expected by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_companies_tool,
    list_fiscal_years_tool,
    list_obligation_categories_tool,
    get_obligation_amount_tool,
    get_total_obligations_tool,
    get_core_obligation_categories_tool,
    list_company_obligations_tool,
    calculate_percentage_of_category_tool,
    get_currency_rate_tool,
]