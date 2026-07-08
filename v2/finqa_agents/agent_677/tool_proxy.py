from __future__ import annotations

"""tool_proxy.py
==================
Expose the domain-specific helper functions from *tools_augmented.py* as
smolagents compatible *tools* so that they can be consumed by
`agent_runner.py` (or any other smolagents based driver script).

Each helper is wrapped in a thin shim decorated with
`@smolagents.tools.tool`.  The decorator turns a plain Python callable into a
`smolagents.Tool` instance whose signature & docstring are automatically
converted into the JSON schema required for the LLM’s tool-calling format.

The resulting `Tool` objects are collected in the module level list `TOOLS`,
which `agent_runner.py` imports and passes to `ToolCallingAgent`.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Low-level helpers that actually query the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_dividend_ids_by_record_date,
    list_component_ids_for_dividend,
    get_component_metadata,
    get_component_per_share_cents,
    get_component_aggregate_millions,
    # – decoys –
    get_dividend_payment_date,
    list_dividend_ids_by_declaration_date,
)

# ---------------------------------------------------------------------------
#  Wrap each helper in a @tool shim
# ---------------------------------------------------------------------------

@_make_tool
def list_dividend_ids_by_record_date_tool(record_date: str) -> List[int]:
    """Return dividend IDs whose *record_date* equals the supplied date.

    Args:
        record_date: Date in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of primary-key IDs (ascending) from the ``dividends`` table
        whose ``record_date`` exactly matches *record_date*.
    """
    return list_dividend_ids_by_record_date(record_date)


@_make_tool
def list_component_ids_for_dividend_tool(dividend_id: int) -> List[int]:
    """List IDs of *all* components that belong to a given dividend.

    Args:
        dividend_id: Primary-key ID of a row in ``dividends``.

    Returns:
        A list of IDs (unordered) from ``dividend_components`` that reference
        *dividend_id* via their foreign-key column ``dividend_id``.
    """
    return list_component_ids_for_dividend(dividend_id)


@_make_tool
def get_component_metadata_tool(component_id: int) -> Dict[str, str]:
    """Return metadata for a dividend component.

    Args:
        component_id: Primary-key of the component row.

    Returns:
        ``{"component_type": str, "currency": str}``.
    """
    return get_component_metadata(component_id)


@_make_tool
def get_component_per_share_cents_tool(component_id: int) -> int:
    """Return the *per-share* amount (in **cents**) for a component.

    Args:
        component_id: Primary-key of the component row.

    Returns:
        Cash per share expressed in cents (integer).  Divide by ``100.0`` to
        convert to US-dollars.
    """
    return get_component_per_share_cents(component_id)


@_make_tool
def get_component_aggregate_millions_tool(component_id: int) -> float:
    """Return the aggregate cash amount (USD millions) for a component.

    Args:
        component_id: Primary-key of the component row.

    Returns:
        Aggregate cash out-flow in *millions* of US-dollars (float).
    """
    return get_component_aggregate_millions(component_id)


# ---------------------------------------------------------------------------
#  Supplementary / distraction tools – not needed for the optimal chain
# ---------------------------------------------------------------------------

@_make_tool
def get_dividend_payment_date_tool(dividend_id: int) -> str:
    """Return the *payment date* (YYYY-MM-DD) for the given dividend. (Decoy)

    Args:
        dividend_id: Primary-key ID of a row in ``dividends``.

    Returns:
        The value of the ``payment_date`` column as a string.
    """
    return get_dividend_payment_date(dividend_id)


@_make_tool
def list_dividend_ids_by_declaration_date_tool(declaration_date: str) -> List[int]:
    """Return dividend IDs whose *declaration_date* equals the supplied date. (Decoy)

    Args:
        declaration_date: Date in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of dividend IDs (ascending) whose ``declaration_date`` matches
        *declaration_date*.
    """
    return list_dividend_ids_by_declaration_date(declaration_date)


# ---------------------------------------------------------------------------
#  Public export expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_dividend_ids_by_record_date_tool,
    list_component_ids_for_dividend_tool,
    get_component_metadata_tool,
    get_component_per_share_cents_tool,
    get_component_aggregate_millions_tool,
    # – decoys –
    get_dividend_payment_date_tool,
    list_dividend_ids_by_declaration_date_tool,
]
