from __future__ import annotations
"""tool_proxy.py
=================
Expose the helper functions in *tools_augmented.py* as smol-agents compatible
Tools.  The agent_runner.py script simply does

    from tool_proxy import TOOLS

so we must:
 1. wrap each business-logic function with `@smolagents.tools.tool`,
 2. give every wrapper a complete, well-formed docstring that lists **all**
    parameters (or explicitly states there are none) and describes the return
    value – this is mandatory so that *smolagents* can build a JSON schema,
 3. export a list called `TOOLS` that contains the wrapped callables in whatever
    order we prefer.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies as _list_companies,
    get_company_id as _get_company_id,
    list_company_plans as _list_company_plans,
    list_plan_years as _list_plan_years,
    get_plan_liability as _get_plan_liability,
    calculate_ratio as _calculate_ratio,
    # distraction helpers --------------------------------------------------
    list_currencies as _list_currencies,
    get_usd_rate as _get_usd_rate,
)

###############################################################################
# Primary tools (needed for the benchmark question)                           #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies represented in the dataset.

    Args:
        None
    Returns:
        A list of company names sorted alphabetically.
    """
    return _list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name: Exact company name (e.g., "Mastercard").
    Returns:
        The integer `company_id` used as a foreign-key in other tables.
    """
    return _get_company_id(company_name)


@_make_tool
def list_company_plans_tool(
    company_id: int, *, plan_type: Optional[str] = None
) -> List[Tuple[int, str, str]]:
    """List benefit plans for a given company, optionally filtered by type.

    Args:
        company_id: Identifier obtained via `get_company_id_tool`.
        plan_type: Optional filter such as "Severance", "Pension", etc. If
            omitted, **all** plans for the company are returned.
    Returns:
        A list of tuples of the form `(plan_id, plan_name, plan_type)` sorted by
        `plan_id`.
    """
    return _list_company_plans(company_id, plan_type=plan_type)


@_make_tool
def list_plan_years_tool(plan_id: int) -> List[int]:
    """Return fiscal years that have liability data for the specified plan.

    Args:
        plan_id: The identifier of the benefit plan, as obtained from
            `list_company_plans_tool`.
    Returns:
        A list of integer fiscal years in ascending order (e.g., `[2005, 2006, …]`).
    """
    return _list_plan_years(plan_id)


@_make_tool
def get_plan_liability_tool(plan_id: int, fiscal_year: int) -> int:
    """Retrieve the USD liability for a benefit plan in a particular year.

    Args:
        plan_id: Identifier of the benefit plan.
        fiscal_year: Four-digit fiscal year (e.g., `2008`).
    Returns:
        The accrued liability expressed in whole U.S. dollars.
    """
    return _get_plan_liability(plan_id, fiscal_year)


@_make_tool
def calculate_ratio_tool(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Compute `numerator / denominator` and format the result.

    Args:
        numerator: Dividend in the ratio.
        denominator: Divisor in the ratio.
        decimals: Number of decimal places to include in the formatted string
            (default = 2).
    Returns:
        A string containing the ratio rounded to *decimals* decimal places.
    """
    return _calculate_ratio(numerator, denominator, decimals=decimals)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def list_currencies_tool() -> List[str]:
    """Return ISO currency codes present in the DB (pure distraction).

    Args:
        None
    Returns:
        A list of three-letter ISO currency codes, e.g., `["EUR", "JPY", "USD"]`.
    """
    return _list_currencies()


@_make_tool
def get_usd_rate_tool(iso_code: str) -> float:
    """Return the USD conversion rate for the specified currency code.

    Args:
        iso_code: Three-letter ISO currency code (e.g., "EUR").
    Returns:
        The amount of *foreign* currency equal to one U.S. dollar on the DB
        snapshot date.
    """
    return _get_usd_rate(iso_code)


###############################################################################
# The list imported by agent_runner.py                                       #
###############################################################################

TOOLS = [
    # primary tools
    list_companies_tool,
    get_company_id_tool,
    list_company_plans_tool,
    list_plan_years_tool,
    get_plan_liability_tool,
    calculate_ratio_tool,
    # extras / distractions
    list_currencies_tool,
    get_usd_rate_tool,
]
