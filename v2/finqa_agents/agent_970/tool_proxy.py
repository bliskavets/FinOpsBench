from __future__ import annotations

"""tool_proxy.py
This module exposes thin wrappers around the helper functions defined in
*tools_augmented.py*.  Each wrapper is decorated with
`smolagents.tools.tool` so that the *smolagents* runtime can discover the
parameter/return types from the docstrings and generate the JSON schema that
is required for function-calling.

The public variable `TOOLS` – a list of all wrapped callables – is what
`agent_runner.py` imports and passes to `ToolCallingAgent`.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers (actual business-logic lives here)                        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_intangible_categories,
    get_intangible_value,
    get_total_intangible_value,
    get_acquisition_purchase_price,
    list_cost_components,
    list_escrow_accounts,
)

###############################################################################
# Core, task-relevant tools                                                   #
###############################################################################

@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of every acquisition stored in the finance database.

    Args:
        None
    Returns:
        A list with the *exact* acquisition names in alphabetical order.
    """
    return list_acquisitions()


@_make_tool
def get_intangible_categories_tool(acquisition_name: str) -> List[str]:
    """Return intangible-asset category names recorded for an acquisition.

    Args:
        acquisition_name: The exact (case-insensitive) name of the acquisition
            whose intangible-asset breakdown you want to inspect.
    Returns:
        A list of category names such as
        ``["Existing Technology", "Customer Relationships", ...]``.
    """
    return get_intangible_categories(acquisition_name)


@_make_tool
def get_intangible_value_tool(acquisition_name: str, category_name: str) -> float:
    """Return the dollar amount (in *millions*) for a given intangible category.

    Args:
        acquisition_name: The acquisition you are querying (case-insensitive).
        category_name:    The intangible-asset category of interest
            (e.g. "Customer Relationships").
    Returns:
        Monetary value expressed in millions of USD that was allocated to the
        requested category.
    """
    return get_intangible_value(acquisition_name, category_name)


@_make_tool
def get_total_intangible_value_tool(acquisition_name: str) -> float:
    """Return the *total* intangible-asset value for an acquisition.

    Args:
        acquisition_name: The acquisition name (case-insensitive).
    Returns:
        Total intangible-asset value in millions of USD.
    """
    return get_total_intangible_value(acquisition_name)

###############################################################################
# Distractor / ancillary tools – not required for the optimal answer         #
###############################################################################

@_make_tool
def get_acquisition_purchase_price_tool(acquisition_name: str) -> float:
    """Return the total purchase price paid for an acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).
    Returns:
        Purchase price expressed in millions of USD.
    """
    return get_acquisition_purchase_price(acquisition_name)


@_make_tool
def list_cost_components_tool(acquisition_name: str) -> List[Dict[str, Any]]:
    """Return a breakdown of acquisition-related cost components.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).
    Returns:
        A list of dictionaries with keys ``cost_type`` and ``amount_millions``.
    """
    return list_cost_components(acquisition_name)


@_make_tool
def list_escrow_accounts_tool(acquisition_name: str) -> List[Dict[str, Any]]:
    """Return escrow-account details linked to an acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).
    Returns:
        A list of dictionaries, each containing ``escrow_holder``,
        ``amount_millions`` and ``release_year``.
    """
    return list_escrow_accounts(acquisition_name)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_acquisitions_tool,
    get_intangible_categories_tool,
    get_intangible_value_tool,
    get_total_intangible_value_tool,
    # --- distractors ------------------------------------------------------
    get_acquisition_purchase_price_tool,
    list_cost_components_tool,
    list_escrow_accounts_tool,
]
