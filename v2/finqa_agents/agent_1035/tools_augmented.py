"""tools_augmented.py – Tooling layer for the augmented synthetic_finance.db

These tools are designed as **abstractions** over the underlying SQLite schema
created by `synthetic_db_generator_augmented.py`.  They purposefully expose only
high-level, task-oriented helper functions so that an LLM agent must compose
multiple tool invocations to arrive at the final answer.

All numeric amounts are expressed in *millions* of U.S. dollars (as stored in
the DB).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection(db_path: Path = DB_PATH):
    """Return a **read-only** connection to the SQLite DB."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database '{db_path}' not found. Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# High-level tools – Reorganizations
# ---------------------------------------------------------------------------

def list_reorganizations() -> List[str]:
    """Return the names of all reorganizations present in the database."""
    query = "SELECT name FROM reorganizations ORDER BY name;"
    with _get_connection() as con:
        return [row[0] for row in con.execute(query)]


def get_reorganization_id(reorg_name: str) -> Optional[int]:
    """Return the primary-key ID for a given reorganization *name* (case-insensitive)."""
    query = "SELECT id FROM reorganizations WHERE LOWER(name) = LOWER(?) LIMIT 1;"
    with _get_connection() as con:
        row = con.execute(query, (reorg_name,)).fetchone()
        return int(row[0]) if row else None


# ---------------------------------------------------------------------------
# Purchase-consideration summary
# ---------------------------------------------------------------------------

def get_total_purchase_consideration(reorg_id: int) -> float:
    """Return the *total* purchase consideration for a given reorganization ID."""
    query = "SELECT total_amount_mm FROM purchase_consideration_summary WHERE reorg_id = ?;"
    with _get_connection() as con:
        row = con.execute(query, (reorg_id,)).fetchone()
        if row is None:
            raise ValueError(f"No purchase-consideration summary found for reorg_id={reorg_id}")
        return float(row[0])


# ---------------------------------------------------------------------------
# Components (individual line-items) helpers
# ---------------------------------------------------------------------------

def list_components_for_reorg(reorg_id: int) -> List[str]:
    """Return the component names that compose the purchase consideration of a reorg."""
    query = (
        "SELECT c.component_name "
        "FROM purchase_consideration_components c "
        "JOIN purchase_consideration_summary s ON c.summary_id = s.id "
        "WHERE s.reorg_id = ? ORDER BY c.component_name;"
    )
    with _get_connection() as con:
        return [row[0] for row in con.execute(query, (reorg_id,))]


def get_component_amount(reorg_id: int, component_name: str) -> Optional[float]:
    """Return the *amount* (in millions) for a specific component within a reorg.

    Parameters
    ----------
    reorg_id : int
        ID of the reorganization (obtainable via `get_reorganization_id`).
    component_name : str
        Exact display name of the component (case-insensitive).
    """
    query = (
        "SELECT c.amount_mm "
        "FROM purchase_consideration_components c "
        "JOIN purchase_consideration_summary s ON c.summary_id = s.id "
        "WHERE s.reorg_id = ? AND LOWER(c.component_name) = LOWER(?) "
        "LIMIT 1;"
    )
    with _get_connection() as con:
        row = con.execute(query, (reorg_id, component_name)).fetchone()
        return float(row[0]) if row else None


# ---------------------------------------------------------------------------
# Financial-instrument layer (one extra hop – mostly for exploration)
# ---------------------------------------------------------------------------

def list_financial_instruments_for_reorg(reorg_id: int) -> List[Dict[str, str]]:
    """Return a list of financial instruments associated with *any* component of a reorg.

    Each element is a dict with keys: instrument_name, instrument_type, component_name.
    """
    query = (
        "SELECT fi.instrument_name, fi.instrument_type, c.component_name "
        "FROM financial_instruments fi "
        "JOIN purchase_consideration_components c ON fi.component_id = c.id "
        "JOIN purchase_consideration_summary s ON c.summary_id = s.id "
        "WHERE s.reorg_id = ?;"
    )
    with _get_connection() as con:
        rows = con.execute(query, (reorg_id,)).fetchall()
    result = []
    for name, typ, comp in rows:
        result.append({
            "instrument_name": name,
            "instrument_type": typ,
            "component_name": comp
        })
    return result


def get_equity_instruments(reorg_id: int) -> List[str]:
    """Return names of instruments that are of type 'equity' for a reorganization."""
    return [info["instrument_name"] for info in list_financial_instruments_for_reorg(reorg_id) if info["instrument_type"].lower() == "equity"]


# ---------------------------------------------------------------------------
# Misc / distractor helpers (not necessary for solving the question)
# ---------------------------------------------------------------------------

def get_average_component_amount(reorg_id: int) -> float:
    """Return the *average* component amount for a reorganization (potential distractor)."""
    query = (
        "SELECT AVG(c.amount_mm) "
        "FROM purchase_consideration_components c "
        "JOIN purchase_consideration_summary s ON c.summary_id = s.id "
        "WHERE s.reorg_id = ?;"
    )
    with _get_connection() as con:
        row = con.execute(query, (reorg_id,)).fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0


def get_component_count(reorg_id: int) -> int:
    """Return how many components a reorganization is composed of (distractor)."""
    query = (
        "SELECT COUNT(*) "
        "FROM purchase_consideration_components c "
        "JOIN purchase_consideration_summary s ON c.summary_id = s.id "
        "WHERE s.reorg_id = ?;"
    )
    with _get_connection() as con:
        row = con.execute(query, (reorg_id,)).fetchone()
        return int(row[0]) if row else 0
