import os
import sqlite3
from typing import List

"""
Tools for interacting with the synthetic finance database **through safe, high-level
functions only**.  These abstractions intentionally expose just enough
information to allow an agent to reason about contractual obligations while
preventing unrestricted SQL access.

NOTE: All monetary amounts are expressed in **millions of US dollars** exactly as
stored in the underlying database.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only connection to the synthetic finance SQLite DB."""
    db_path = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")
    # The immutable=1 query parameter opens the DB in read-only mode (SQLite ≥3.22)
    uri = f"file:{db_path}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


def _fetch_one(query: str, params: tuple):
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_contractual_obligation_types() -> List[str]:
    """Return a list of all obligation type names currently tracked in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT obligation_type FROM contractual_obligations ORDER BY obligation_type ASC")
        return [r[0] for r in cur.fetchall()]


def get_total_amount_for_obligation(obligation_type: str) -> float:
    """Return the *total* contractual amount (in millions of dollars) for the specified obligation type.

    Parameters
    ----------
    obligation_type : str
        The exact name of the obligation type, e.g., ``"lease obligations"``.
    """
    result = _fetch_one(
        "SELECT total FROM contractual_obligations WHERE obligation_type = ?",
        (obligation_type,),
    )
    if result is None:
        raise ValueError(f"Obligation type '{obligation_type}' not found in database")
    return float(result)


# Mini-registry of the actual tools that an agent platform may inspect
# (helpful when using automatic reflection / __all__ inspection)
__all__ = [
    "list_contractual_obligation_types",
    "get_total_amount_for_obligation",
]
