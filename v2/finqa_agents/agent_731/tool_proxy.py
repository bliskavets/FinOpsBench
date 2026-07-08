"""tool_proxy.py – wrappers that turn the helper functions in
*tools_augmented.py* into smolagents-compatible **tools**.

Only metadata (type hints + Google-style docstrings) is added; no business
logic is changed.  All wrapped callables are collected in the *TOOLS* list so
that *agent_runner.py* can import and pass them to the agent.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_names,
    get_company_id_by_name,
    list_company_plans,
    get_plan_id,
    get_contribution_amount_thousand,
    list_yearly_contributions_for_plan,
    get_multi_employer_total_for_company_year,
    list_available_years_for_company,
)

###############################################################################
# Wrapper functions – the only purpose is to satisfy smolagents’ JSON-schema  #
# extraction (Google-style docstrings are mandatory).                         #
###############################################################################


@_make_tool
def get_company_names_tool() -> List[str]:
    """Return the names of all companies stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of company names.
    """

    return get_company_names()


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Translate a human-readable company *name* into its internal identifier.

    Args:
        company_name (str): Case-sensitive company name, e.g. "SL Green Realty Corp".

    Returns:
        int: The corresponding ``company_id`` or **0** if the company is not
        found.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def list_company_plans_tool(
    company_id: int, *, category_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """List benefit plans that belong to a company.

    Args:
        company_id (int): Identifier obtained via ``get_company_id_by_name_tool``.
        category_filter (Optional[str], optional): If provided, only plans whose
            *category* equals this value (e.g. "multi_employer") are returned.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``plan_id``, ``short_name`` and
        ``category``.
    """

    return list_company_plans(company_id, category_filter)


@_make_tool
def get_plan_id_tool(company_id: int, plan_short_name: str) -> int:
    """Return the internal ``plan_id`` for the given company & plan name.

    Args:
        company_id (int): Internal identifier of the company.
        plan_short_name (str): Human-readable short name, e.g. "Pension Plan".

    Returns:
        int: Unique ``plan_id`` or **0** if the plan does not exist.
    """

    return get_plan_id(company_id, plan_short_name)


@_make_tool
def get_contribution_amount_thousand_tool(plan_id: int, year: int) -> int:
    """Return the contribution amount for a specific plan & year.

    Args:
        plan_id (int): Internal identifier of the benefit plan.
        year (int): Calendar year (e.g. 2017).

    Returns:
        int: Contribution amount expressed in **thousands** of US dollars, or
        **0** if the record is missing.
    """

    return get_contribution_amount_thousand(plan_id, year)


@_make_tool
def list_yearly_contributions_for_plan_tool(plan_id: int) -> Dict[int, int]:
    """Return every year/amount pair available for a plan.

    Args:
        plan_id (int): Internal identifier of the benefit plan.

    Returns:
        Dict[int, int]: Mapping ``{year: amount_thousand}`` covering all
        available years.
    """

    return list_yearly_contributions_for_plan(plan_id)


@_make_tool
def get_multi_employer_total_for_company_year_tool(company_id: int, year: int) -> int:
    """Fetch the *aggregate* multi-employer contributions for a company & year.

    Args:
        company_id (int): Internal identifier of the company.
        year (int): Calendar year (e.g. 2017).

    Returns:
        int: Total contributions across all multi-employer plans (thousands of
        USD) or **0** if unavailable.
    """

    return get_multi_employer_total_for_company_year(company_id, year)


@_make_tool
def list_available_years_for_company_tool(company_id: int) -> List[int]:
    """List calendar years for which *any* contribution data exist for a company.

    Args:
        company_id (int): Internal identifier of the company.

    Returns:
        List[int]: Sorted list of distinct calendar years.
    """

    return list_available_years_for_company(company_id)


###############################################################################
# Aggregate the exposed tools – *agent_runner.py* expects this symbol.        #
###############################################################################

TOOLS = [
    get_company_names_tool,
    get_company_id_by_name_tool,
    list_company_plans_tool,
    get_plan_id_tool,
    get_contribution_amount_thousand_tool,
    list_yearly_contributions_for_plan_tool,
    get_multi_employer_total_for_company_year_tool,
    list_available_years_for_company_tool,
]
