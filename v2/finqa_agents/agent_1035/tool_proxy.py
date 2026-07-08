from __future__ import annotations

"""tool_proxy.py – Glue layer exposing DB helper functions as *smolagents* tools.

This file simply wraps the domain-specific helper functions defined in
`tools_augmented.py` with the `@tool` decorator required by the HuggingFace
*smolagents* library.  The resulting callables are collected in the `TOOLS`
list which is imported by `agent_runner.py`.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reorganizations,
    get_reorganization_id,
    list_components_for_reorg,
    get_component_amount,
    get_total_purchase_consideration,
    list_financial_instruments_for_reorg,
    get_equity_instruments,
    get_average_component_amount,
    get_component_count,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so that the LLM agent can call them
# ---------------------------------------------------------------------------


@_make_tool
def list_reorganizations_tool() -> List[str]:
    """Return the names of all reorganizations present in the database.

    Returns:
        List[str]: Alphabetically sorted reorganization names.
    """

    return list_reorganizations()


@_make_tool
def get_reorganization_id_tool(reorg_name: str) -> Optional[int]:
    """Look up the internal identifier of a reorganization.

    Args:
        reorg_name: Exact (case-insensitive) name of the reorganization.

    Returns:
        The integer primary-key ID if found, otherwise *None*.
    """

    return get_reorganization_id(reorg_name)


@_make_tool
def list_components_for_reorg_tool(reorg_id: int) -> List[str]:
    """List purchase-consideration components for a given reorganization.

    Args:
        reorg_id: Primary-key ID of the target reorganization.

    Returns:
        Component names sorted alphabetically.
    """

    return list_components_for_reorg(reorg_id)


@_make_tool
def get_component_amount_tool(reorg_id: int, component_name: str) -> Optional[float]:
    """Retrieve the monetary amount allocated to a component.

    Args:
        reorg_id: Identifier of the reorganization that contains the component.
        component_name: Display name of the component (case-insensitive).

    Returns:
        Amount in millions of USD if found, else *None*.
    """

    return get_component_amount(reorg_id, component_name)


@_make_tool
def get_total_purchase_consideration_tool(reorg_id: int) -> float:
    """Return the *total* purchase consideration for a reorganization.

    Args:
        reorg_id: Primary-key identifier.

    Returns:
        Total purchase consideration in millions of USD.
    """

    return get_total_purchase_consideration(reorg_id)


# ---------------------------- Optional / exploratory tools ----------------------------


@_make_tool
def list_financial_instruments_for_reorg_tool(reorg_id: int) -> List[Dict[str, Any]]:
    """List all financial instruments linked to a reorganization.

    Args:
        reorg_id: Identifier of the reorganization.

    Returns:
        A list of dictionaries with keys ``instrument_name``, ``instrument_type``
        and ``component_name``.
    """

    return list_financial_instruments_for_reorg(reorg_id)


@_make_tool
def get_equity_instruments_tool(reorg_id: int) -> List[str]:
    """Return equity-type instruments for a reorganization.

    Args:
        reorg_id: Reorganization identifier.

    Returns:
        Names of instruments whose type is "equity".
    """

    return get_equity_instruments(reorg_id)


@_make_tool
def get_average_component_amount_tool(reorg_id: int) -> float:
    """Compute the arithmetic average component amount for a reorganization.

    Args:
        reorg_id: Target reorganization identifier.

    Returns:
        Average amount in millions of USD.
    """

    return get_average_component_amount(reorg_id)


@_make_tool
def get_component_count_tool(reorg_id: int) -> int:
    """Count how many components compose a reorganization's purchase consideration.

    Args:
        reorg_id: Reorganization identifier.

    Returns:
        Number of distinct components.
    """

    return get_component_count(reorg_id)


# ---------------------------------------------------------------------------
# Aggregate the decorated callables in the order expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_reorganizations_tool,
    get_reorganization_id_tool,
    list_components_for_reorg_tool,
    get_component_amount_tool,
    get_total_purchase_consideration_tool,
    list_financial_instruments_for_reorg_tool,
    get_equity_instruments_tool,
    get_average_component_amount_tool,
    get_component_count_tool,
]
