from __future__ import annotations

"""tool_proxy.py

Expose the same domain-specific helper functions defined in
`tools_augmented.py`, but wrapped with the `@tool` decorator from
HuggingFace *smolagents* so they can be consumed by a `ToolCallingAgent`.

The public symbol re-exported here is `TOOLS`: a list containing every
wrapped callable.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Original helper functions (un-decorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_tax_balance_snapshots,
    get_snapshot_amount_thousands,
    list_snapshot_components,
    list_tax_movements_for_year,
    get_tax_movement_value,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each helper function is exposed through a decorated
# function whose docstring *fully* describes its parameters and return value,
# satisfying the schema-generation rules enforced by *smolagents*.
# ---------------------------------------------------------------------------


@_make_tool
def list_tax_balance_snapshots_tool() -> List[Dict]:
    """Return metadata for **every** snapshot of unrecognised tax benefits.

    Returns:
        List[Dict]: Each dictionary contains the keys
            • ``snapshot_id`` (int)
            • ``fiscal_year`` (int)
            • ``balance_date`` (str)
    """

    return list_tax_balance_snapshots()


@_make_tool
def get_snapshot_amount_thousands_tool(snapshot_id: int) -> int:  # noqa: D401
    """Return the monetary amount (in thousands USD) for a given snapshot.

    Args:
        snapshot_id (int): Identifier previously obtained from
            :pyfunc:`list_tax_balance_snapshots_tool`.

    Returns:
        int: Amount for the selected snapshot expressed in *thousands* of US
        dollars.
    """

    return get_snapshot_amount_thousands(snapshot_id)


# ---------------------------------------------------------------------------
# The following helpers are *decoys* – they are **not** needed for obtaining
# the correct answer but are exposed to mimic a noisy real-world toolkit.
# ---------------------------------------------------------------------------


@_make_tool
def list_snapshot_components_tool(snapshot_id: int) -> List[Tuple[str, int]]:
    """Break a snapshot into its component lines (purely supplementary).

    Args:
        snapshot_id (int): Identifier of the snapshot whose breakdown is
            requested.

    Returns:
        List[Tuple[str, int]]: Tuples of ``(component_type, value_thousands)``.
    """

    return list_snapshot_components(snapshot_id)


@_make_tool
def list_tax_movements_for_year_tool(fiscal_year: int) -> List[Dict]:
    """List every movement entry recorded for a particular fiscal year.

    Args:
        fiscal_year (int): Fiscal year to inspect (e.g., 2008).

    Returns:
        List[Dict]: Each dict contains keys ``entry_id``, ``description``,
        ``value_thousands`` and ``sign`` ('add' or 'reduce').
    """

    return list_tax_movements_for_year(fiscal_year)


@_make_tool
def get_tax_movement_value_tool(entry_id: int) -> Tuple[int, str]:
    """Return the (value_thousands, sign) pair for a movement entry.

    Args:
        entry_id (int): Identifier obtained from
            :pyfunc:`list_tax_movements_for_year_tool`.

    Returns:
        Tuple[int, str]: A tuple where the first element is the value in
        thousands of USD and the second element is the sign ('add' or
        'reduce').
    """

    return get_tax_movement_value(entry_id)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_tax_balance_snapshots_tool,
    get_snapshot_amount_thousands_tool,
    list_snapshot_components_tool,
    list_tax_movements_for_year_tool,
    get_tax_movement_value_tool,
]
