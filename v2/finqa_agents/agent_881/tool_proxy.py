from __future__ import annotations
"""tool_proxy.py
---------------------------------------------------------------------
Expose the domain-specific helpers found in ``tools_augmented.py`` as
*smolagents-compatible* tools.  Each wrapper must have a **Google-style**
(docstring parsing friendly) docstring so that the JSON schema generator inside
`smolagents` can infer the parameter types and descriptions without error.
"""

from typing import List

from smolagents.tools import tool as _make_tool

import tools_augmented as ta

###############################################################################
#                               WRAPPER TOOLS
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of all companies present in the synthetic database.

    Args:
        None
    Returns:
        A list containing the full legal names of every company in the
        ``companies`` table, sorted alphabetically.
    """

    return ta.list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Resolve a company’s numeric identifier.

    Args:
        company_name: The full (case-insensitive) legal name of the company.
    Returns:
        The unique integer *company_id* associated with the supplied company
        name.
    """

    return ta.get_company_id(company_name)


@_make_tool
def get_retirement_plan_ids_tool(company_id: int, plan_type: str | None = None) -> List[int]:
    """List retirement-plan identifiers that belong to a company.

    Args:
        company_id: Numeric id obtained via ``get_company_id_tool``.
        plan_type: Optional textual filter such as ``"401k"`` or ``"Pension"``.
            When provided, only plans whose ``plan_type`` matches are returned.
    Returns:
        A list of integer *plan_id* values.  The list can be empty when the
        company has no matching plans.
    """

    return ta.get_retirement_plan_ids(company_id, plan_type)


@_make_tool
def get_plan_type_tool(plan_id: int) -> str:
    """Return the textual plan type for a given retirement-plan id.

    Args:
        plan_id: Numeric identifier of the retirement plan.
    Returns:
        The ``plan_type`` string (e.g., ``"401k"``, ``"Pension"``) that
        corresponds to the supplied ``plan_id``.
    """

    return ta.get_plan_type(plan_id)


@_make_tool
def get_quarterly_contributions_tool(plan_id: int, year: int) -> List[int]:
    """Fetch the four quarterly contribution amounts for a plan in a year.

    Args:
        plan_id: Numeric identifier of the retirement plan.
        year: Fiscal year of interest (e.g., ``2002``).
    Returns:
        A list containing **exactly four** integers – the dollar amounts
        contributed in quarters Q1 through Q4, in chronological order.
    """

    return ta.get_quarterly_contributions(plan_id, year)


@_make_tool
def list_years_with_contributions_tool(plan_id: int) -> List[int]:
    """List fiscal years for which quarterly data exist for the supplied plan.

    Args:
        plan_id: Numeric identifier of the retirement plan.
    Returns:
        A list of integers, each representing a fiscal year that has complete
        (4-quarter) contribution data for the specified plan.
    """

    return ta.list_years_with_contributions(plan_id)


@_make_tool
def calculate_percentage_change_tool(old_value: int | float, new_value: int | float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Value to compare against the baseline.
    Returns:
        The percent change calculated as ``((new_value − old_value) / old_value) × 100``.
    """

    return ta.calculate_percentage_change(old_value, new_value)


@_make_tool
def get_total_company_contributions_tool(company_id: int, year: int) -> int:
    """Return aggregate retirement contributions a company made in a year.

    Args:
        company_id: Numeric company identifier from ``get_company_id_tool``.
        year: Fiscal year of interest (e.g., ``2001``).
    Returns:
        The sum (in whole dollars) of *all* retirement-plan contributions the
        company made during the specified year.
    """

    return ta.get_total_company_contributions(company_id, year)


@_make_tool
def get_average_quarterly_contribution_tool(year: int) -> float:
    """Return the database-wide average quarterly contribution for ``year``.

    Args:
        year: Fiscal year (e.g., ``2002``).
    Returns:
        The mean contribution amount per quarter across **all** companies and
        plans for the requested year.
    """

    return ta.get_average_quarterly_contribution(year)

###############################################################################
#                         TOOL REGISTRY (ORDER SENSIBLE)
###############################################################################

TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    get_retirement_plan_ids_tool,
    get_plan_type_tool,
    get_quarterly_contributions_tool,
    list_years_with_contributions_tool,
    calculate_percentage_change_tool,
    get_total_company_contributions_tool,
    get_average_quarterly_contribution_tool,
]
