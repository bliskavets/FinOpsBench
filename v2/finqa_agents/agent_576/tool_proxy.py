from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same capability set found in *tools_augmented.py*
so that `agent_runner.py` (or any other user-written driver) can interact with
those helpers through HuggingFace’s *smolagents* Tool-calling API.

Each public function from *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator so the agent can discover their signatures
and call them at runtime.  The wrapped functions are gathered inside the
`TOOLS` list, which `agent_runner.py` imports directly.
"""

from typing import List

from tools_augmented import (
    list_available_period_labels,
    get_period_id,
    list_payment_components,
    get_component_id,
    get_amount,
    sum_all_components_for_period,
    get_random_archived_amount,
)

# ---------------------------------------------------------------------------
# smolagents instrumentation
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env provides it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Tool wrappers (Google-style docstrings as required by smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def list_available_period_labels_tool() -> List[str]:
    """Return every period label contained in the database."""

    return list_available_period_labels()


@_make_tool
def get_period_id_tool(label: str) -> int:
    """Translate a human-readable period *label* into its numeric ID.

    Args:
        label: Period label such as "2010", "total", etc.

    Returns:
        Numeric identifier representing the period.
    """

    return get_period_id(label)


@_make_tool
def list_payment_components_tool() -> List[str]:
    """List the names of every commitment component tracked in the system."""

    return list_payment_components()


@_make_tool
def get_component_id_tool(name: str) -> int:
    """Convert a component *name* (e.g. "operating_leases") to its numeric ID.

    Args:
        name: Component name.

    Returns:
        Numeric identifier corresponding to the component.
    """

    return get_component_id(name)


@_make_tool
def get_amount_tool(period_id: int, component_id: int) -> int:
    """Retrieve the USD amount for a given (period, component) pair.

    Args:
        period_id: Numeric period identifier.
        component_id: Numeric component identifier.

    Returns:
        Dollar amount stored for the specified combination.
    """

    return get_amount(period_id, component_id)


# --------------------------- supplementary / decoy ---------------------------


@_make_tool
def sum_all_components_for_period_tool(label: str) -> int:
    """Return the arithmetic sum of *all* components for the supplied period.

    Args:
        label: Period label (e.g., "2010").

    Returns:
        Sum of every component for that period, in USD.
    """

    return sum_all_components_for_period(label)


@_make_tool
def get_random_archived_amount_tool() -> int:
    """Return a totally irrelevant archived amount (intentional distraction)."""

    return get_random_archived_amount()


# ---------------------------------------------------------------------------
# Registry expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_period_labels_tool,
    get_period_id_tool,
    list_payment_components_tool,
    get_component_id_tool,
    get_amount_tool,
    # supplementary / decoy tools
    sum_all_components_for_period_tool,
    get_random_archived_amount_tool,
]
