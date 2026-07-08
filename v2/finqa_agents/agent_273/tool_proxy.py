from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the exact same helpers that exist in *tools_augmented.py* as
smolagents-compatible callable tools so that `agent_runner.py` can import the
`TOOLS` list and pass it straight to a `ToolCallingAgent`.

The real business logic lives in *tools_augmented.py* – this file is only a
lightweight wrapper layer that decorates each function with
`smolagents.tools.tool` (renamed to ``_make_tool``) and then bundles the
wrapped callables into the `TOOLS` list expected by *agent_runner.py*.
"""

from typing import List

from tools_augmented import (
    resolve_entity_id,
    resolve_date_id,
    fetch_cumulative_return_by_ids,
    is_first_value_greater,
    list_all_indices,
    fetch_average_transaction_price,
)

# ---------------------------------------------------------------------------
#  smolagents decorator – we import it under a short alias identical to the
#  pattern shown in the reference implementation.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents provided in eval env
    raise ImportError(
        "The 'smolagents' package is required to build the tool proxy. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#  One thin wrapper per underlying helper
# ---------------------------------------------------------------------------


@_make_tool
def resolve_entity_id_tool(entity_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a company or index.

    Args:
        entity_name: Human-readable name (case-insensitive), e.g.
            "apple inc ." or "s&p information technology index".

    Returns:
        Integer primary key used inside the synthetic SQLite database.
    """
    return resolve_entity_id(entity_name)


@_make_tool
def resolve_date_id_tool(date_label: str) -> int:
    """Return the internal identifier for a fiscal date label.

    Args:
        date_label: Fiscal period label such as "september2018".

    Returns:
        Integer primary key for the specified date.
    """
    return resolve_date_id(date_label)


@_make_tool
def fetch_cumulative_return_by_ids_tool(entity_id: int, date_id: int) -> float:
    """Retrieve the cumulative total shareholder return for the given IDs.

    Args:
        entity_id: Internal entity identifier (see ``resolve_entity_id``).
        date_id: Internal date identifier (see ``resolve_date_id``).

    Returns:
        Cumulative return value as a float.
    """
    return fetch_cumulative_return_by_ids(entity_id, date_id)


@_make_tool
def is_first_value_greater_tool(first_value: float, second_value: float) -> bool:
    """Compare two numbers and check if the first strictly exceeds the second.

    Args:
        first_value: First numeric value.
        second_value: Second numeric value.

    Returns:
        ``True`` if ``first_value`` > ``second_value`` else ``False``.
    """
    return is_first_value_greater(first_value, second_value)


# ---------------------------------------------------------------------------
#  Extra / distraction helpers – not required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def list_all_indices_tool() -> List[str]:
    """Return the list of all index-type entity names stored in the DB."""
    return list_all_indices()


@_make_tool
def fetch_average_transaction_price_tool(entity_name: str, year: int) -> float:
    """Return the (synthetic) average equity-transaction price for an entity.

    Args:
        entity_name: Human-readable entity name.
        year: Four-digit calendar year (e.g., 2017).
    """
    return fetch_average_transaction_price(entity_name, year)


# ---------------------------------------------------------------------------
#  Aggregate everything into the TOOLS list expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_entity_id_tool,
    resolve_date_id_tool,
    fetch_cumulative_return_by_ids_tool,
    is_first_value_greater_tool,
    # optional / noisy helpers
    list_all_indices_tool,
    fetch_average_transaction_price_tool,
]
