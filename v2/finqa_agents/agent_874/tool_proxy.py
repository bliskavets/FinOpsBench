from __future__ import annotations
"""SmolAgents **tool proxy** for the augmented contractual-obligations
synthetic environment.

The ONLY purpose of this module is to expose the helper functions defined in
``tools_augmented.py`` to a *smolagents* LLM agent.  Each helper is wrapped
with the ``@_make_tool`` decorator so that smolagents can automatically
produce the JSON schema needed for function-calling.

The list named ``TOOLS`` is imported by ``agent_runner.py``.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_snapshot_dates,
    get_snapshot_id,
    list_obligation_types,
    get_obligation_type_id,
    fetch_amount_millions,
    get_total_obligations_amount,
    # supplementary / distraction helpers
    get_category_total,
    get_random_recent_snapshot,
)

# ---------------------------------------------------------------------------
# Thin wrappers with GOOGLE-STYLE docstrings (required by smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def list_snapshot_dates_tool() -> List[str]:
    """Return every snapshot date stored in the finance database.

    Returns:
        List[str]: A list of dates in ISO format (``YYYY-MM-DD``) ordered in
            ascending order.
    """

    return list_snapshot_dates()


@_make_tool
def get_snapshot_id_tool(date_iso: str) -> Optional[int]:
    """Translate a snapshot *date* to its internal numeric identifier.

    Args:
        date_iso (str): Date in ISO format, for example ``"2017-12-30"``.

    Returns:
        Optional[int]: The corresponding ``snapshot_id`` or ``None`` if the
            date does not exist in the database.
    """

    return get_snapshot_id(date_iso)


@_make_tool
def list_obligation_types_tool() -> List[str]:
    """List every obligation type recorded in the database.

    Returns:
        List[str]: Human-readable obligation type names sorted alphabetically.
    """

    return list_obligation_types()


@_make_tool
def get_obligation_type_id_tool(type_name: str) -> Optional[int]:
    """Resolve an obligation *type name* to its internal numeric id.

    Args:
        type_name (str): Case-insensitive obligation type, for example
            ``"capital purchase obligations"``.

    Returns:
        Optional[int]: Internal ``type_id`` or ``None`` if the name is not
            found.
    """

    return get_obligation_type_id(type_name)


@_make_tool
def fetch_amount_millions_tool(type_id: int, snapshot_id: int) -> Optional[int]:
    """Fetch the obligation amount for a specific *(type, snapshot)* pair.

    Args:
        type_id (int): Internal identifier of the obligation type.
        snapshot_id (int): Internal identifier of the snapshot date.

    Returns:
        Optional[int]: Amount expressed in **millions of USD**, or ``None`` if
            the record is missing.
    """

    return fetch_amount_millions(type_id, snapshot_id)


@_make_tool
def get_total_obligations_amount_tool(snapshot_id: int) -> Optional[int]:
    """Return the **grand total** contractual obligations for a snapshot.

    Args:
        snapshot_id (int): Internal identifier of the snapshot date.

    Returns:
        Optional[int]: Total contractual obligations (millions of USD) or
            ``None`` if the value is unavailable.
    """

    return get_total_obligations_amount(snapshot_id)


# ---------------------------  supplementary / noise  ---------------------------


@_make_tool
def get_category_total_tool(category_name: str, date_iso: str) -> Optional[int]:
    """Return the sum of all obligations that belong to *a category* on a date.

    Args:
        category_name (str): Broad category label, e.g. ``"lease"`` or
            ``"debt"``.
        date_iso (str): Snapshot date in ISO format (``YYYY-MM-DD``).

    Returns:
        Optional[int]: Aggregated amount (millions of USD) or ``None`` if the
            category/date combination does not exist.
    """

    return get_category_total(category_name, date_iso)


@_make_tool
def get_random_recent_snapshot_tool() -> Tuple[str, int]:
    """Return an arbitrary recent snapshot (date and id).

    Returns:
        Tuple[str, int]: A tuple ``(date_iso, snapshot_id)`` chosen by the
            system.  This tool is provided mostly for exploratory purposes and
            is **not** required for the optimal solution.
    """

    return get_random_recent_snapshot()


# ---------------------------------------------------------------------------
# Public registry of tools consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_snapshot_dates_tool,
    get_snapshot_id_tool,
    list_obligation_types_tool,
    get_obligation_type_id_tool,
    fetch_amount_millions_tool,
    get_total_obligations_amount_tool,
    # supplementary / distractions
    get_category_total_tool,
    get_random_recent_snapshot_tool,
]