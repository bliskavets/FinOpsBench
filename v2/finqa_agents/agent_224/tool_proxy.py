from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same callable tools that live in
`tools_augmented.py`, but wrapped with `@_make_tool` from the
HuggingFace *smolagents* library so that they can be plugged straight
into a `ToolCallingAgent` (see `agent_runner.py`).

It also performs a quick check on import to make sure that the
*augmented* SQLite database (which the tools query) exists and already
contains the required tables.  If the file is missing or was
over-written by another synthetic environment, we rebuild it using
`synthetic_db_generator_augmented.build_database`.
"""

###############################################################################
# Ensure the *augmented* database is present before we expose any tools
###############################################################################

import sqlite3
from pathlib import Path
from typing import List, Optional

DB_PATH = Path("synthetic_finance.db")


def _ensure_augmented_database() -> None:
    """Create/repair the SQLite file so that all augmented tables exist."""

    from synthetic_db_generator_augmented import build_database as _build_db

    rebuild_needed = not DB_PATH.exists()

    if not rebuild_needed:
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='share_classes';"
                )
                rebuild_needed = cur.fetchone() is None
        except sqlite3.DatabaseError:
            rebuild_needed = True

    if rebuild_needed:
        _build_db(DB_PATH)


_ensure_augmented_database()

###############################################################################
# Import the low-level helper functions that actually query the database
###############################################################################

from tools_augmented import (
    list_share_classes,
    get_share_class_id_by_name,
    list_authorized_share_categories,
    get_authorized_shares,
    list_treasury_activity_types,
    get_treasury_activity_shares,
    # Legacy / decoy helpers
    get_legacy_total_authorized_shares,
    get_legacy_treasury_issued_shares,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Wrap each helper with @_make_tool so that *smolagents* sees a proper schema
###############################################################################


@_make_tool
def list_share_classes_tool() -> List[str]:
    """Return every share-class name present in the database.

    Returns:
        list[str]: For example ``["common", "preferred"]``.
    """

    return list_share_classes()


@_make_tool
def get_share_class_id_by_name_tool(name: str) -> Optional[int]:
    """Translate a share-class *name* (e.g. ``"common"``) into its numeric ID.

    Args:
        name (str): Human-readable share-class name.

    Returns:
        Optional[int]: ``share_class_id`` or ``None`` if the class is absent.
    """

    return get_share_class_id_by_name(name)


@_make_tool
def list_authorized_share_categories_tool() -> List[str]:
    """List every distinct *category* appearing in ``authorized_shares``.

    Returns:
        list[str]: For example
        ``["equity_compensation_future_issuance", "employee_stock_purchase_plan"]``.
    """

    return list_authorized_share_categories()


@_make_tool
def get_authorized_shares_tool(
    fiscal_year: int, *, share_class_id: int, category: str
) -> Optional[int]:
    """Fetch the authorised-share count for the given key.

    Args:
        fiscal_year (int): Fiscal year such as 2011.
        share_class_id (int): Numeric ID of the share class.
        category (str): Category string – e.g. ``"equity_compensation_future_issuance"``.

    Returns:
        Optional[int]: Number of authorised shares or ``None`` if missing.
    """

    return get_authorized_shares(fiscal_year, share_class_id, category)


@_make_tool
def list_treasury_activity_types_tool() -> List[str]:
    """Return every distinct ``activity_type`` in ``treasury_activity``.

    Returns:
        list[str]: e.g. ``["stock_option_exercise", "share_buyback", …]``.
    """

    return list_treasury_activity_types()


@_make_tool
def get_treasury_activity_shares_tool(
    fiscal_year: int, *, share_class_id: int, activity_type: str
) -> Optional[int]:
    """Sum shares affected by a treasury activity for the given filters.

    Positive values mean shares *left* treasury (i.e., were issued).

    Args:
        fiscal_year (int): Fiscal year (e.g. 2011).
        share_class_id (int): Numeric ID of the share class.
        activity_type (str): Activity type such as ``"stock_option_exercise"``.

    Returns:
        Optional[int]: Aggregate ``shares_affected`` or ``None`` if no rows.
    """

    return get_treasury_activity_shares(fiscal_year, share_class_id, activity_type)


# ---------------------------------------------------------------------------
# Legacy / decoy helpers – included for parity with the original toolset
# ---------------------------------------------------------------------------


@_make_tool
def get_legacy_total_authorized_shares_tool(fiscal_year: int) -> Optional[int]:
    """Return *legacy* authorised-share total (may be outdated).

    Args:
        fiscal_year (int): Fiscal year.

    Returns:
        Optional[int]: Legacy figure or ``None`` if absent.
    """

    return get_legacy_total_authorized_shares(fiscal_year)


@_make_tool
def get_legacy_treasury_issued_shares_tool(fiscal_year: int) -> Optional[int]:
    """Return *legacy* treasury-issued share count (may be outdated).

    Args:
        fiscal_year (int): Fiscal year.

    Returns:
        Optional[int]: Legacy value or ``None`` if absent.
    """

    return get_legacy_treasury_issued_shares(fiscal_year)

###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_share_classes_tool,
    get_share_class_id_by_name_tool,
    list_authorized_share_categories_tool,
    get_authorized_shares_tool,
    list_treasury_activity_types_tool,
    get_treasury_activity_shares_tool,
    # Decoys
    get_legacy_total_authorized_shares_tool,
    get_legacy_treasury_issued_shares_tool,
]
