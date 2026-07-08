from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same tool-set that exists in *tools_augmented.py*
so that `agent_runner.py` (or any other client code) can obtain a ready-made
list of *smol-agents* tools via the ``TOOLS`` variable.

Each public callable from *tools_augmented.py* is wrapped by the
``@_make_tool`` decorator provided by *smol-agents*.  The decorator converts
the Python function signature + docstring into the JSON schema that the LLM
runtime uses for structured tool calls.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers (NOT smol-agents tools yet)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_revenue,
    list_revenue_years,
    search_variance_factor,
    list_factors_by_category,
    get_factor_amount,
)

###############################################################################
# Wrapper functions – each decorated so smol-agents can introspect parameters #
###############################################################################


@_make_tool
def get_revenue_tool(year: int) -> float:  # noqa: D401
    """Return the company’s *net revenue* for a specific fiscal year.

    Args:
        year: Fiscal year whose net revenue you wish to retrieve (e.g., 2009).

    Returns:
        Net revenue expressed in **millions of USD**.
    """

    return get_revenue(year)


@_make_tool
def list_revenue_years_tool() -> List[int]:
    """List all fiscal years that have revenue data in the database.

    Returns:
        A list of integers representing fiscal years (e.g., ``[2008, 2009]``).
    """

    return list_revenue_years()


@_make_tool
def search_variance_factor_tool(keyword: str) -> List[Dict[str, str]]:
    """Search variance-factor descriptions for a *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside factor descriptions (e.g., "retail").

    Returns:
        A list of dictionaries each containing the keys ``id``, ``description``,
        and ``category`` for the matching rows.
    """

    return search_variance_factor(keyword)


@_make_tool
def list_factors_by_category_tool(category: str) -> List[str]:
    """Return variance-factor IDs belonging to a supplied *category*.

    Args:
        category: Category label (e.g., ``"pricing"`` or ``"demand"``).

    Returns:
        A list of factor IDs that fall under the given category.
    """

    return list_factors_by_category(category)


@_make_tool
def get_factor_amount_tool(factor_id: str) -> float:
    """Return the variance amount linked to a particular *factor_id*.

    Args:
        factor_id: Primary key of the variance factor (e.g., ``"retail_electric_price"``).

    Returns:
        Variance amount expressed in **millions of USD**.
    """

    return get_factor_amount(factor_id)

# ---------------------------------------------------------------------------
# Public list that *agent_runner.py* expects to import                       
# ---------------------------------------------------------------------------

TOOLS = [
    get_revenue_tool,
    list_revenue_years_tool,
    search_variance_factor_tool,
    list_factors_by_category_tool,
    get_factor_amount_tool,
]
