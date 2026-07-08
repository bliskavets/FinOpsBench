from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Exposes the toolbox for *smolagents* so that ``agent_runner.py`` can wire the
LLM to the underlying domain-specific helpers defined in *tools_augmented.py*.

Each helper function from *tools_augmented.py* is wrapped with the
``@tool`` decorator supplied by *smolagents* and exported via the ``TOOLS``
list which the runner script imports.
"""

from typing import List, Dict, Any, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers (raw, undecorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_unconditional_purchase_obligations,
    list_obligation_categories,
    get_obligation_items_for_category,
    get_yearly_purchase_obligation,
    average_non_total_yearly_obligations,
    list_all_obligation_items,
    get_total_for_category,
)

# ---------------------------------------------------------------------------
# Wrapped versions exposed to the LLM
# ---------------------------------------------------------------------------


@_make_tool
def get_total_unconditional_purchase_obligations_tool() -> float:
    """Return the *aggregate* unconditional purchase-obligation amount (all years).

    Returns:
        float: Total unconditional purchase obligations (USD millions).
    """
    return get_total_unconditional_purchase_obligations()


@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """List every high-level purchase-obligation category present in the DB.

    Returns:
        List[str]: Category names such as "helium", "hyco", etc.
    """
    return list_obligation_categories()


@_make_tool
def get_obligation_items_for_category_tool(category_name: str) -> List[Dict[str, Any]]:
    """Retrieve obligation items that belong to *category_name*.

    Args:
        category_name (str): Obligation category (e.g. "helium").

    Returns:
        List[dict]: Each dict contains ``description`` (str) and ``amount`` (float).
    """
    return get_obligation_items_for_category(category_name)


# --------------------------- Auxiliary / decoy -----------------------------

@_make_tool
def get_yearly_purchase_obligation_tool(year: str) -> float:
    """Return the purchase-obligation amount for a specific *year* label.

    Args:
        year (str): Year label such as "2019", "thereafter", or "total".

    Returns:
        float: Obligation amount for the given year (USD millions).
    """
    return get_yearly_purchase_obligation(year)


@_make_tool
def average_non_total_yearly_obligations_tool() -> float:
    """Compute the arithmetic mean of yearly obligations excluding the overall total.

    Returns:
        float: Average yearly obligation (USD millions).
    """
    return average_non_total_yearly_obligations()


@_make_tool
def list_all_obligation_items_tool() -> List[Tuple[str, str, float]]:
    """Return *(category, description, amount)* for **all** obligation items.

    Returns:
        List[Tuple[str, str, float]]: Detailed list for exploratory purposes.
    """
    return list_all_obligation_items()


@_make_tool
def get_total_for_category_tool(category_name: str) -> float:
    """Return the summed amount of obligations within *category_name*.

    Args:
        category_name (str): Category to aggregate (e.g. "hyco").

    Returns:
        float: Total obligations for that category (USD millions).
    """
    return get_total_for_category(category_name)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_total_unconditional_purchase_obligations_tool,
    list_obligation_categories_tool,
    get_obligation_items_for_category_tool,
    get_yearly_purchase_obligation_tool,
    average_non_total_yearly_obligations_tool,
    list_all_obligation_items_tool,
    get_total_for_category_tool,
]
