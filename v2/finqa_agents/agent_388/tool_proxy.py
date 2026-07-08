from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific tools implemented in *tools_augmented.py* to the
*smolagents* framework so that `agent_runner.py` can import and use them.

Each underlying function is wrapped with the `@tool` decorator provided by
`smolagents`.  The decorator converts the plain Python callable into a
`smolagents.Tool` instance whose JSON schema is derived from the function’s
signature and docstring – exactly what the agent needs for Tool Calling.

The wrapper functions do **no business logic**; they merely forward the call
and docs.  This keeps the single source of truth for computations inside
`tools_augmented.py` while satisfying the agent’s interface requirements.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* implementations from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_opening_balance as _get_opening_balance,
    list_movement_categories as _list_movement_categories,
    get_movement_amount as _get_movement_amount,
    get_category_description as _get_category_description,
    get_share_repurchase_total_cost as _get_share_repurchase_total_cost,
    get_company_name as _get_company_name,
)

# ---------------------------------------------------------------------------
# Wrap each function with the @_make_tool decorator
# ---------------------------------------------------------------------------

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years that contain uncertain-tax-position data.

    Returns:
        A list of years available in the database, e.g. ``[2013, 2014, 2015]``.
    """

    return _list_available_years()


@_make_tool
def get_opening_balance_tool(year: int) -> float:
    """Return the January-1 opening balance for *year* (in millions USD).

    Args:
        year: Fiscal year of interest (e.g., ``2015``).

    Returns:
        Opening balance expressed in millions of U.S. dollars.
    """

    return _get_opening_balance(year)


@_make_tool
def list_movement_categories_tool(year: int) -> List[str]:
    """List movement category codes that have entries for the given *year*.

    Args:
        year: Fiscal year (e.g., ``2015``).

    Returns:
        A list of category codes such as ``["ADD_CURR", "FX"]``.
    """

    return _list_movement_categories(year)


@_make_tool
def get_movement_amount_tool(year: int, category_code: str) -> float:
    """Return the total amount for a movement *category* within *year*.

    Args:
        year: Fiscal year (e.g., ``2015``).
        category_code: Movement category code (e.g., ``"ADD_CURR"``).

    Returns:
        Amount in millions of USD (positive or negative).
    """

    return _get_movement_amount(year, category_code)


@_make_tool
def get_category_description_tool(category_code: str) -> str:
    """Provide a human-readable description of a movement category.

    Args:
        category_code: Code to describe, such as ``"ADD_CURR"``.

    Returns:
        Description string for the category.
    """

    return _get_category_description(category_code)


# --------------------------- Irrelevant / noise tools ---------------------------

@_make_tool
def get_share_repurchase_total_cost_tool(year: int) -> Optional[float]:
    """Return total cost of share repurchases for *year* (millions USD).

    Args:
        year: Fiscal year.

    Returns:
        Total cost in millions of U.S. dollars, or ``None`` if unavailable.
    """

    return _get_share_repurchase_total_cost(year)


@_make_tool
def get_company_name_tool() -> str:
    """Return the company name stored in the metadata table (noise tool)."""

    return _get_company_name()


# ---------------------------------------------------------------------------
# List that *agent_runner.py* expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    get_opening_balance_tool,
    list_movement_categories_tool,
    get_movement_amount_tool,
    get_category_description_tool,
    get_share_repurchase_total_cost_tool,  # distraction
    get_company_name_tool,                 # distraction
]