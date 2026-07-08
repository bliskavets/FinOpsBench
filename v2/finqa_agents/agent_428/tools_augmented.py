import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Sequence, Union

"""
A richer toolset built on top of the augmented synthetic_finance.db.
The goal is to expose granular helpers that, when chained together,
allow a reasoning agent to recover the desired information while
navigating some potentially distracting data.

Glossary
========
• "snapshot" – A quarterly balance-sheet cut-off date (YYYY-MM-DD).
• "component" – A slice of the home-equity portfolio, e.g. "HELOC",
  "FixedRate", or "Other".
• "loan_components" – Contains the $-amount (in billions) of each
  component for a given snapshot.

The most relevant path to the correct answer is:
1. Discover that a snapshot exists for 2015-12-31.
2. Fetch the HELOC component amount for that snapshot.
3. Compute, or otherwise recover, the total home-equity amount for the
   same snapshot (e.g. by summing all component amounts).
4. Compute 100×HELOC ÷ TOTAL to obtain the percentage.

No single tool reveals the final answer outright; at least three hops
are necessary.
"""

###########################################################################
# Internal helpers (NOT exposed to the agent)                             #
###########################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Run the DB generator first."
        )
    # Isolation_level=None → autocommit off; read-only is sufficient
    return sqlite3.connect(str(_DB_PATH))


def _fetchone(cur: sqlite3.Cursor):
    row = cur.fetchone()
    return row[0] if row else None

###########################################################################
# Exposed tools                                                           #
###########################################################################

def list_snapshot_dates() -> List[str]:
    """Return all snapshot dates available, sorted ascending (YYYY-MM-DD)."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT snapshot_date FROM snapshots ORDER BY snapshot_date;")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def list_component_types_for_snapshot(snapshot_date: str) -> List[str]:
    """Return every component_type present for the given snapshot date."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT component_type
            FROM loan_components lc
            JOIN snapshots s ON s.id = lc.snapshot_id
            WHERE s.snapshot_date = ?
            ORDER BY component_type;
            """,
            (snapshot_date,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_component_amount(snapshot_date: str, component_type: str) -> Optional[float]:
    """
    Return the numeric amount (in billions USD) for the requested component
    on the specified snapshot date. None means the pair does not exist.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_billion
            FROM loan_components lc
            JOIN snapshots s ON s.id = lc.snapshot_id
            WHERE s.snapshot_date = ? AND lc.component_type = ?;
            """,
            (snapshot_date, component_type),
        )
        value = _fetchone(cur)
        return float(value) if value is not None else None
    finally:
        conn.close()


def sum_components(snapshot_date: str, component_types: Sequence[str]) -> Optional[float]:
    """
    Return the sum (in billions) of the provided component_types for the
    given snapshot. If any component is missing, it is treated as 0.
    Returns None if the snapshot does not exist at all.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        # First check that the snapshot exists.
        cur.execute("SELECT 1 FROM snapshots WHERE snapshot_date = ?;", (snapshot_date,))
        if cur.fetchone() is None:
            return None

        q_marks = ",".join("?" for _ in component_types)
        params = [snapshot_date, *component_types]
        cur.execute(
            f"""
            SELECT COALESCE(SUM(amount_billion), 0)
            FROM loan_components lc
            JOIN snapshots s ON s.id = lc.snapshot_id
            WHERE s.snapshot_date = ? AND lc.component_type IN ({q_marks});
            """,
            params,
        )
        total = _fetchone(cur)
        return float(total) if total is not None else 0.0
    finally:
        conn.close()


def simple_math_percentage(part: Union[int, float], whole: Union[int, float]) -> float:
    """
    Return 100 * part / whole as a float. Raises ValueError on division by 0.
    The agent can round or format the result afterwards as desired.
    """
    whole_val = float(whole)
    if whole_val == 0:
        raise ValueError("'whole' value cannot be zero for percentage calculation")
    return float(part) / whole_val * 100.0


def get_macro_trend(trend_date: str) -> Optional[Dict[str, float]]:
    """Return macro-trend metrics (fed_funds_rate, national_hpi) for a date."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fed_funds_rate, national_hpi
            FROM macro_trends
            WHERE trend_date = ?;
            """,
            (trend_date,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return {"fed_funds_rate": float(row[0]), "national_hpi": float(row[1])}
    finally:
        conn.close()

###########################################################################
# Public symbols                                                          #
###########################################################################

__all__ = [
    "list_snapshot_dates",
    "list_component_types_for_snapshot",
    "get_component_amount",
    "sum_components",
    "simple_math_percentage",
    "get_macro_trend",
]
