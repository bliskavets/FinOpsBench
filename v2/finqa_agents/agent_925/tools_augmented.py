"""tools_augmented.py
---------------------------------------------------------------------
A richer collection of abstractions built on top of the augmented
`synthetic_finance.db` produced by *synthetic_db_generator_augmented.py*.

The goal is to expose ONLY high-level, finance-domain utilities; direct
SQL access is *not* provided.  Combining several tools is required to
retrieve the information needed for the question, encouraging multi-hop
reasoning.
---------------------------------------------------------------------
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

# ------------------------------------------------------------------
# Location of the database (same folder as this file)
# ------------------------------------------------------------------
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ------------------------------------------------------------------
# Helper – internal use only (not exposed as a tool)
# ------------------------------------------------------------------

def _connect():
    """Context-manager helper that yields a sqlite3 cursor."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        yield conn.cursor()
    finally:
        conn.close()

# ------------------------------------------------------------------
# TOOL 1
# ------------------------------------------------------------------

def list_securities_by_classification(classification: str) -> List[Tuple[int, str]]:
    """
    Return a list of (security_id, security_name) pairs that belong to the
    requested *classification* (e.g. "HTM", "AFS", "TRADING").  If no
    securities match, an empty list is returned.
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name
            FROM securities
            WHERE classification = ?
            ORDER BY id
            """,
            (classification.upper(),),
        )
        return [(int(r[0]), str(r[1])) for r in cur.fetchall()]

# ------------------------------------------------------------------
# TOOL 2
# ------------------------------------------------------------------

def get_security_valuation(security_id: int, as_of_date: str, basis: str) -> float:
    """
    Retrieve the *amount_millions* for a single security on a specific date
    and measurement *basis* ("cost" or "fair").

    Raises
    ------
    ValueError
        If no matching record exists.
    """
    if basis.lower() not in {"cost", "fair"}:
        raise ValueError("basis must be either 'cost' or 'fair'.")

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM security_valuations
            WHERE security_id = ? AND as_of_date = ? AND measurement_basis = ?
            """,
            (security_id, as_of_date, basis.lower()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No valuation found for security_id={security_id} on {as_of_date} ({basis})."
            )
        return float(row[0])

# ------------------------------------------------------------------
# TOOL 3
# ------------------------------------------------------------------

def aggregate_valuations(amounts: List[float]) -> float:
    """
    Given a list of numeric *amounts*, return their sum rounded to one
    decimal place (to emulate financial rounding conventions).
    """
    return round(sum(amounts), 1)

# ------------------------------------------------------------------
# TOOL 4 (re-exported from the simple environment for convenience)
# ------------------------------------------------------------------

def percentage_change(original_value: float, new_value: float) -> float:
    """
    Calculate percentage change from *original_value* to *new_value*.

        (new − original) / original × 100

    Returned value is rounded to one decimal place.
    """
    if original_value == 0:
        raise ZeroDivisionError("Original value cannot be zero when computing percentage change.")
    return round((new_value - original_value) / original_value * 100.0, 1)

# ------------------------------------------------------------------
# Additional (non-essential) tools to add distractors
# ------------------------------------------------------------------

def list_all_classifications() -> List[str]:
    """Return a sorted list of unique security classifications in the DB."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT classification FROM securities;")
        return sorted(cls for (cls,) in cur.fetchall())


def get_security_ids_with_valuation_above(threshold: float, basis: str = "fair") -> List[int]:
    """
    Return IDs of securities whose latest available *basis* valuation is
    above *threshold* (in millions).

    This tool is deliberately **not** required for the true solution, but
    may mislead an uninformed agent.
    """
    if basis.lower() not in {"cost", "fair"}:
        raise ValueError("basis must be either 'cost' or 'fair'.")
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT security_id
            FROM security_valuations
            WHERE measurement_basis = ? AND amount_millions > ?
            GROUP BY security_id
            """,
            (basis.lower(), threshold),
        )
        return [int(r[0]) for r in cur.fetchall()]
