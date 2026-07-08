#!/usr/bin/env python3
"""
 tools.py

A small collection of helper functions ("tools") that an agent can use to
interact – in a controlled, abstracted manner – with the underlying synthetic
SQLite database (`synthetic_finance.db`).

The tools deliberately expose *only* the information granularity needed to
solve the target question.  They do **not** offer raw SQL execution – instead
an agent has to combine multiple tool calls to first discover which records
exist and then fetch the numeric values it cares about.

All amounts are stored in *millions of U.S. dollars*, exactly as they appear in
the original prompt.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration – the DB location can be overridden via the FINANCE_DB_PATH
# environment variable (useful for testing); otherwise we fall back to the
# default filename produced by `synthetic_db_generator.py`.
# ---------------------------------------------------------------------------
DEFAULT_DB_FILENAME = "synthetic_finance.db"
DB_PATH = Path(os.getenv("FINANCE_DB_PATH", DEFAULT_DB_FILENAME))


# ---------------------------------------------------------------------------
# Internal helper for DB connections – kept private so that the agent cannot
# obtain a cursor directly.
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at '{DB_PATH.absolute()}', but the file does not exist."
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_reorganization_items() -> List[str]:
    """Return a list of all item names currently stored in the reorganisation table.

    Useful as a *discovery* step so the agent can learn which labels exist
    before requesting specific monetary values.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT item_name FROM reorganization_items ORDER BY id ASC;"
        )
        rows = cur.fetchall()
    # Flatten the list of tuples and normalise to plain strings.
    return [row[0] for row in rows]


def get_reorganization_amount(item_name: str) -> Optional[float]:
    """Return the amount (in millions of USD) for the provided item name.

    The lookup is *case-insensitive* and requires an exact match after
    normalisation (i.e. trimming leading/trailing whitespace and lowering the
    case).  If no matching row is found, the function returns ``None``.
    """
    if not item_name:
        return None

    item_name_normalised = item_name.strip().lower()

    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
              FROM reorganization_items
             WHERE LOWER(item_name) = ?
            LIMIT 1;
            """,
            (item_name_normalised,),
        )
        row = cur.fetchone()

    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Exposed list of tools for automatic tool-discovery libraries (e.g.
# HuggingFace `smol-agents`).  The `__all__` symbol makes it clear which
# objects should be importable when doing a wildcard import.
# ---------------------------------------------------------------------------
__all__ = [
    "list_reorganization_items",
    "get_reorganization_amount",
]
