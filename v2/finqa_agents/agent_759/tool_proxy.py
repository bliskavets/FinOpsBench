"""tool_proxy.py – Provide smolagents-compatible wrappers around
all helper functions defined in *tools_augmented.py*.

Each wrapper is decorated with `@_make_tool`, which turns a normal Python
callable into a JSON-schema compliant tool object that a *smolagents*
`ToolCallingAgent` can invoke.  The decorated callables are collected in the
`TOOLS` list so that *agent_runner.py* can simply do:

    from tool_proxy import TOOLS

and hand that list straight to the agent.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists (build on-the-fly if necessary)
# ---------------------------------------------------------------------------
DB_FILE = Path("synthetic_finance.db")
if not DB_FILE.exists():
    # Lazily create the augmented DB in the current working directory.
    from synthetic_db_generator_augmented import main as _build_augmented_db

    _build_augmented_db()

# ---------------------------------------------------------------------------
# Import the *real* domain-logic functions we want to expose.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    get_rate_id,
    get_swap_ids_by_rate,
    get_all_active_swap_ids,
    get_usd_current_notional_for_swaps,
    list_all_instrument_categories,
    get_total_inactive_swap_notional,
    get_rate_list,
)

# Decorator supplied by *smolagents* to register a function as a tool.
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
# PRIMARY TOOLS – required to answer the percentage question
###############################################################################


@_make_tool
def get_rate_id_tool(rate_percent: str) -> Optional[int]:
    """Return the internal *rate_id* for a given interest-rate string.

    Args:
        rate_percent: Exact interest-rate text, for example ``"3.95%"``.

    Returns:
        The integer identifier associated with the rate if it exists; otherwise
        ``None``.
    """
    return get_rate_id(rate_percent)


@_make_tool
def get_swap_ids_by_rate_tool(rate_id: int) -> List[int]:
    """Retrieve swap identifiers that reference a specific *rate_id*.

    Args:
        rate_id: The identifier obtained from :pyfunc:`get_rate_id_tool`.

    Returns:
        A list of swap-table primary keys that point to the supplied rate.
    """
    return get_swap_ids_by_rate(rate_id)


@_make_tool
def get_all_active_swap_ids_tool() -> List[int]:
    """Return the ids of every *active* swap instrument in the database.

    Args:
    Returns:
        A list of swap identifiers whose underlying instrument status is
        ``"active"``.
    """
    return get_all_active_swap_ids()


@_make_tool
def get_usd_current_notional_for_swaps_tool(swap_ids: List[int]) -> int:
    """Aggregate USD/current notionals for the supplied swap list.

    Args:
        swap_ids: Collection of swap identifiers for which to total the
            notional amounts.

    Returns:
        Sum of USD-denominated, *current* notional amounts (zero when none are
        applicable).
    """
    return get_usd_current_notional_for_swaps(swap_ids)

###############################################################################
# SUPPLEMENTARY / DISTRACTION TOOLS – not needed for optimal reasoning path
###############################################################################


@_make_tool
def list_all_instrument_categories_tool() -> List[str]:
    """List every distinct instrument category present in the master table.

    Args:
    Returns:
        A list such as ``["swap", "bond", "option", ...]``.
    """
    return list_all_instrument_categories()


@_make_tool
def get_total_inactive_swap_notional_tool() -> int:
    """Compute USD/current notional for *inactive* swaps.

    Args:
    Returns:
        The aggregate notional (integer dollars) associated with inactive swap
        positions.
    """
    return get_total_inactive_swap_notional()


@_make_tool
def get_rate_list_tool() -> List[str]:
    """Return every interest-rate string stored in the database.

    Args:
    Returns:
        A sorted list of rate strings, e.g. ``["1.90%", "2.75%", ...]``.
    """
    return get_rate_list()

# ---------------------------------------------------------------------------
# List of all exported tool callables – imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_rate_id_tool,
    get_swap_ids_by_rate_tool,
    get_all_active_swap_ids_tool,
    get_usd_current_notional_for_swaps_tool,
    list_all_instrument_categories_tool,
    get_total_inactive_swap_notional_tool,
    get_rate_list_tool,
]
