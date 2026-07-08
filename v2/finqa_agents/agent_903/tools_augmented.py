import sqlite3
from typing import List, Tuple, Optional

"""
This module exposes a richer – and slightly more low-level – set of tools that
work on the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The goal is that an agent has to take at least **two hops** (and usually more)
through these helpers in order to assemble the facts required for the
question.  At the same time, we deliberately provide a handful of extra
utility functions that are **irrelevant** to the core task so that a naïve
exploration strategy may follow red-herrings.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not meant to be called directly by an LLM – but they are
# ordinary Python functions so nothing stops it either).  The public facing
# helpers further below provide a cleaner façade.
# ---------------------------------------------------------------------------

def _connect():
    """Return a fresh connection to the SQLite DB."""
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
# CORE, TASK-RELEVANT TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def get_lease_type_id(lease_type_name: str) -> int:
    """Return the primary-key ID for a given *lease_type* (e.g. "operating").

    This is typically the *first* hop an agent would take before it can query
    any monetary figures because amounts are stored referencing the numeric
    IDs – not the human-readable names.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT id FROM lease_type WHERE name = ?;", (lease_type_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease_type '{lease_type_name}'.")
        return int(row[0])
    finally:
        conn.close()


def get_year_label_id(label: str) -> int:
    """Return the primary-key ID for a given *year_label* (e.g. "2010")."""
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT id FROM year_label WHERE label = ?;", (label,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown year_label '{label}'.")
        return int(row[0])
    finally:
        conn.close()


def get_lease_payment_amount(lease_type_id: int, year_label_id: int) -> int:
    """Return *amount_millions* for the given foreign-key combination.

    Parameters
    ----------
    lease_type_id : int
        The numeric ID typically obtained via `get_lease_type_id()`.
    year_label_id : int
        The numeric ID typically obtained via `get_year_label_id()`.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM lease_payment
            WHERE lease_type_id = ? AND year_label_id = ?;
            """,
            (lease_type_id, year_label_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No payment record for the given combination.")
        return int(row[0])
    finally:
        conn.close()


def list_all_year_labels_for_lease_type(lease_type_id: int) -> List[Tuple[str, int]]:
    """Return [(label, amount)] for *all* year rows of a lease type.

    Useful for an agent to *explore* what information is available before
    deciding which row constitutes the *current* portion etc.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT y.label, lp.amount_millions
            FROM year_label y
            JOIN lease_payment lp ON lp.year_label_id = y.id
            WHERE lp.lease_type_id = ?
            ORDER BY y.seq;
            """,
            (lease_type_id,),
        )
        return [(row[0], int(row[1])) for row in cur.fetchall()]
    finally:
        conn.close()


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return a *percentage* string (e.g. "10.8%") for the given values."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero while computing a percentage.")
    pct = numerator / denominator * 100
    format_spec = f".{'0' if decimals == 0 else str(decimals)}f"
    return format(pct, format_spec) + "%"

# ---------------------------------------------------------------------------
# DISTRACTION / OPTIONAL TOOL FUNCTIONS – these are *NOT* necessary for the
# target question but are realistic utilities that might tempt an agent that
# does not plan carefully.
# ---------------------------------------------------------------------------


def list_asset_categories() -> List[str]:
    """Return a list of all asset-category names (purely for distraction)."""
    conn = _connect()
    try:
        cur = conn.execute("SELECT name FROM asset_category ORDER BY id;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_random_asset_description(category_name: str) -> Optional[str]:
    """Return *one* random asset description within a given category.

    This has zero relevance to the lease-liability computation but gives the
    agent something else to poke at.
    """
    import random

    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT a.description
            FROM asset a
            JOIN asset_category c ON a.category_id = c.id
            WHERE c.name = ?;
            """,
            (category_name,),
        )
        rows = [row[0] for row in cur.fetchall()]
        return random.choice(rows) if rows else None
    finally:
        conn.close()
