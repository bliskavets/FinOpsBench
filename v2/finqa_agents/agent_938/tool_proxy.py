from __future__ import annotations

"""tool_proxy.py – exposes the augmented SQLite helper-functions as
*smolagents* tools so that agent_runner.py can import and use them.

Every wrapper is created with the `@_make_tool` decorator which converts the
Python function into a JSON-schema aware Tool object accepted by
`smolagents.ToolCallingAgent`.

The public API (TOOLS list) matches exactly the logical helpers defined in
`tools_augmented.py` plus two distraction helpers, keeping parity with the
original agent implementation inside *agent.py*.
"""

from typing import List, Optional, Dict, Any  # noqa: F401 – used in annotations

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists *before* importing the low-level helpers.
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import _ensure_augmented_db as _ensure_db  # type: ignore
except ImportError:
    # Fallback: if the helper is missing for some reason we silently ignore it;
    # tools_augmented will fail in a predictable way if the DB is absent.
    def _ensure_db():  # noqa: D401 – minimal stub
        """Best-effort stub if *_ensure_augmented_db* cannot be imported."""
        pass

# Build / validate DB right away
_ensure_db()

# ---------------------------------------------------------------------------
# Import domain-specific helper functions *after* the DB is ready.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_categories_for_company,
    get_category_id,
    list_cost_categories,
    list_fiscal_years,
    get_fiscal_year_id,
    list_currencies,
    get_currency_id,
    get_capitalized_cost,
    get_total_costs_for_company_year,
    retrieve_random_commentary,
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                                  WRAPPERS                                   #
###############################################################################

@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return the full list of company names present in the database.

    Returns:
        Alphabetically sorted list of company names.
    """
    return list_all_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate *company_name* to its internal surrogate key.

    Args:
        company_name: The exact company name (case-insensitive match allowed).
    Returns:
        Integer identifier of the company or ``None`` if not found.
    """
    return get_company_id(company_name)


@_make_tool
def list_categories_for_company_tool(company_id: int) -> List[str]:
    """List all cost-category names that have data for *company_id*.

    Args:
        company_id: Surrogate key obtained via ``get_company_id_tool``.
    Returns:
        Alphabetically sorted category names belonging to the company.
    """
    return list_categories_for_company(company_id)


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Map a cost-category name to its internal identifier.

    Args:
        category_name: Exact category label (e.g., "net capitalized costs").
    Returns:
        Surrogate key of the category or ``None`` if absent.
    """
    return get_category_id(category_name)


@_make_tool
def list_cost_categories_tool() -> List[str]:
    """Return every cost category present in the warehouse.

    Returns:
        List of category names sorted alphabetically.
    """
    return list_cost_categories()


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years stored in the database.

    Returns:
        Sorted list of calendar years (e.g., [2016, 2017, 2018]).
    """
    return list_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> Optional[int]:
    """Translate a calendar *year* to its surrogate key.

    Args:
        year: Calendar year such as 2018.
    Returns:
        Internal identifier for the year or ``None`` if missing.
    """
    return get_fiscal_year_id(year)


@_make_tool
def list_currencies_tool() -> List[str]:
    """Return the ISO currency codes represented in the data warehouse.

    Returns:
        List of codes like ["CAD", "USD"].
    """
    return list_currencies()


@_make_tool
def get_currency_id_tool(code: str) -> Optional[int]:
    """Map an ISO currency *code* to its surrogate key.

    Args:
        code: ISO currency code, e.g., "USD".
    Returns:
        Surrogate key for the currency or ``None`` if unknown.
    """
    return get_currency_id(code)


@_make_tool
def get_capitalized_cost_tool(
    company_id: int,
    category_id: int,
    fiscal_year_id: int,
    currency_code: str = "USD",
) -> Optional[int]:
    """Return the amount for a single (company, category, year, currency) tuple.

    Args:
        company_id: Identifier obtained via ``get_company_id_tool``.
        category_id: Identifier obtained via ``get_category_id_tool``.
        fiscal_year_id: Identifier from ``get_fiscal_year_id_tool``.
        currency_code: ISO currency code (default "USD").
    Returns:
        Amount in whole currency units or ``None`` if the record is absent.
    """
    return get_capitalized_cost(company_id, category_id, fiscal_year_id, currency_code)


# -------------------------- Optional / distractor -------------------------- #

@_make_tool
def get_total_costs_for_company_year_tool(
    company_id: int,
    fiscal_year_id: int,
    currency_code: str = "USD",
) -> Optional[int]:
    """Return the *sum* of all categories for a company in a fiscal year.

    Args:
        company_id: Company identifier.
        fiscal_year_id: Fiscal year identifier.
        currency_code: ISO code, default "USD".
    Returns:
        Aggregate amount or ``None`` if no data exists for the parameters.
    """
    return get_total_costs_for_company_year(company_id, fiscal_year_id, currency_code)


@_make_tool
def retrieve_random_commentary_tool() -> str:
    """Return a narrative footnote unrelated to quantitative analysis.

    Returns:
        A boiler-plate commentary string.
    """
    return retrieve_random_commentary()

###############################################################################
#                                PUBLIC LIST                                  #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_id_tool,
    list_categories_for_company_tool,
    get_category_id_tool,
    list_cost_categories_tool,
    list_fiscal_years_tool,
    get_fiscal_year_id_tool,
    list_currencies_tool,
    get_currency_id_tool,
    get_capitalized_cost_tool,
    get_total_costs_for_company_year_tool,
    retrieve_random_commentary_tool,
]