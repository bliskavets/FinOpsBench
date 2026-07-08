from __future__ import annotations

"""tool_proxy.py – exposes every helper in *tools_augmented.py* as a
smol-agents compatible Tool object so that `agent_runner.py` can import the
`TOOLS` list and feed it to the LLM agent.

The wrappers below do **no** additional logic – they simply forward the call to
its real implementation while adding the @_make_tool decorator so that
smol-agents can introspect signatures and docstrings.
"""

from typing import Any, Dict, List

from tools_augmented import (
    list_companies_by_type,
    get_fiscal_years_for_company,
    get_period_id_for_company_year,
    list_lifo_entries_for_period,
    get_provision_amount_for_period,
    list_other_cost_categories,
    get_total_other_costs,
)
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Primary tools – required to solve the LIFO-provision question
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_by_type_tool(company_type: str) -> List[Dict[str, Any]]:
    """Return the id & name of every company whose *type* matches `company_type`.

    Args:
        company_type: Desired company type (e.g. "successor", "predecessor").
    Returns:
        A list of dicts with keys ``id`` and ``name``.
    """
    return list_companies_by_type(company_type)


@_make_tool
def get_fiscal_years_for_company_tool(company_id: int) -> List[int]:
    """List the fiscal years recorded for the specified company.

    Args:
        company_id: Primary-key of the company.
    Returns:
        Sorted list of 4-digit fiscal years.
    """
    return get_fiscal_years_for_company(company_id)


@_make_tool
def get_period_id_for_company_year_tool(company_id: int, fiscal_year: int) -> int:
    """Return the internal period identifier for a company/year pair.

    Args:
        company_id: Primary-key of the company.
        fiscal_year: Fiscal year (e.g. 2008).
    Returns:
        Integer period_id.
    """
    return get_period_id_for_company_year(company_id, fiscal_year)


@_make_tool
def list_lifo_entries_for_period_tool(period_id: int) -> List[Dict[str, Any]]:
    """Return every LIFO entry (amount & kind) booked in the period.

    Args:
        period_id: Internal identifier of the fiscal period.
    Returns:
        List of dicts with keys ``amount_million`` and ``entry_kind``.
    """
    return list_lifo_entries_for_period(period_id)


@_make_tool
def get_provision_amount_for_period_tool(period_id: int) -> float:
    """Sum of LIFO *provisions* (ignoring credits/adjustments) for the period.

    Args:
        period_id: Internal identifier of the fiscal period.
    Returns:
        Provision amount in millions of USD.
    """
    return get_provision_amount_for_period(period_id)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – not needed for the optimal answer
# ---------------------------------------------------------------------------


@_make_tool
def list_other_cost_categories_tool(period_id: int) -> List[str]:
    """Return the names of non-LIFO cost categories booked in the period.

    Args:
        period_id: Internal identifier of the fiscal period.
    Returns:
        Alphabetically sorted list of cost-category names.
    """
    return list_other_cost_categories(period_id)


@_make_tool
def get_total_other_costs_tool(period_id: int) -> float:
    """Return the total of *non-LIFO* costs recorded in the period (red herring).

    Args:
        period_id: Internal identifier of the fiscal period.
    Returns:
        Total of other costs in millions of USD.
    """
    return get_total_other_costs(period_id)


# ---------------------------------------------------------------------------
# The list imported by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_by_type_tool,
    get_fiscal_years_for_company_tool,
    get_period_id_for_company_year_tool,
    list_lifo_entries_for_period_tool,
    get_provision_amount_for_period_tool,
    list_other_cost_categories_tool,
    get_total_other_costs_tool,
]
