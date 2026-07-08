from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-domain helpers contained in ``tools_augmented.py``
as **smolagents–compatible** tools so that ``agent_runner.py`` can import the
``TOOLS`` list and build a ``ToolCallingAgent`` around them.

The wrappers do *not* add any business logic – they simply satisfy the JSON-
schema expectations enforced by the ``@tool`` decorator (i.e. every argument
present in the signature must be documented inside an "Args:" section).
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_fiscal_years,
    get_fiscal_period_id,
    fetch_allowance_balance,
    calculate_percentage_change,
    # –– decoys / distraction helpers ––
    fetch_inventory_balance,
    fetch_allowance_movements,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of *all* companies found in the synthetic database.

    Args:
    Returns:
        Ordered list with every company name.
    """

    return list_companies()


@_make_tool
def list_fiscal_years_tool(company_name: str) -> List[int]:
    """List the fiscal years stored for *company_name*.

    Args:
        company_name: Exact (case-insensitive) company name as stored in the DB.
    Returns:
        Ascending list of fiscal years (integers).
    """

    return list_fiscal_years(company_name)


@_make_tool
def get_fiscal_period_id_tool(company_name: str, fiscal_year: int) -> int:
    """Translate *(company_name, fiscal_year)* into the internal primary-key id.

    Args:
        company_name: Exact company name.
        fiscal_year:  Fiscal year of interest (e.g. 2015).
    Returns:
        Integer id representing that fiscal period inside the DB.
    """

    return get_fiscal_period_id(company_name, fiscal_year)


@_make_tool
def fetch_allowance_balance_tool(fiscal_period_id: int, stage: str) -> int:
    """Return the allowance balance for *fiscal_period_id* at the given *stage*.

    Args:
        fiscal_period_id: Primary-key id obtained by
            ``get_fiscal_period_id_tool``.
        stage: Either "begin" or "end" (case-insensitive).
    Returns:
        Allowance balance (thousands of USD).
    """

    return fetch_allowance_balance(fiscal_period_id, stage)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Starting (baseline) value.
        new_value: Ending value.
    Returns:
        Percentage change rounded to one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)


###############################################################################
#                           Decoy / distraction tools
###############################################################################

@_make_tool
def fetch_inventory_balance_tool(fiscal_period_id: int, stage: str) -> int:
    """Fetch an inventory-reserve balance (irrelevant to the final answer).

    Args:
        fiscal_period_id: Primary-key id for the fiscal period.
        stage: "begin" or "end".
    Returns:
        Inventory reserve balance (thousands of USD).
    """

    return fetch_inventory_balance(fiscal_period_id, stage)


@_make_tool
def fetch_allowance_movements_tool(fiscal_period_id: int) -> Tuple[int, int]:
    """Return the charges and deductions recorded for the allowance account.

    Args:
        fiscal_period_id: Primary-key id for the fiscal period.
    Returns:
        Tuple ``(charges_expenses, deductions)`` both in thousands of USD.
    """

    return fetch_allowance_movements(fiscal_period_id)


###############################################################################
# Public toolbox – imported by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_companies_tool,
    list_fiscal_years_tool,
    get_fiscal_period_id_tool,
    fetch_allowance_balance_tool,
    calculate_percentage_change_tool,
    # –– decoys ––
    fetch_inventory_balance_tool,
    fetch_allowance_movements_tool,
]
