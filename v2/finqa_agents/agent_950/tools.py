"""tools.py

A collection of high-level helper functions ("tools") that give controlled,
abstract access to the synthetic finance database.  They purposefully avoid
exposing raw SQL, forcing any consumer (e.g., an LLM agent) to compose several
calls in order to obtain the information necessary for the task.

Every public function is a potential tool for the agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Configuration ----------------------------------------------------------------
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers -------------------------------------------------------------
# ---------------------------------------------------------------------------

def _connect(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance database."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    # Use `uri=True` with mode=ro to prevent accidental writes.
    return sqlite3.connect(f"file:{target.as_posix()}?mode=ro", uri=True)


def _fetchone(query: str, params: tuple[Any, ...] = ()) -> Any:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _fetchall(query: str, params: tuple[Any, ...] = ()) -> List[tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


# ---------------------------------------------------------------------------
# Public tool functions -------------------------------------------------------
# ---------------------------------------------------------------------------


def list_activity_rows() -> List[str]:
    """Return a list of all row names recorded in the restricted stock activity table."""
    rows = _fetchall("""
        SELECT row_name
        FROM restricted_stock_activity
        ORDER BY id
    """)
    return [r[0] for r in rows]


def find_row_ids_by_keyword(keyword: str) -> List[int]:
    """Return the IDs of table rows whose *row_name* contains the supplied keyword (case-insensitive)."""
    rows = _fetchall(
        """
        SELECT id
        FROM restricted_stock_activity
        WHERE LOWER(row_name) LIKE '%' || LOWER(?) || '%'
        ORDER BY id
    """,
        (keyword,),
    )
    return [r[0] for r in rows]


def get_row_name(row_id: int) -> str:
    """Given a row ID, return the full *row_name* string."""
    return _fetchone(
        "SELECT row_name FROM restricted_stock_activity WHERE id = ?", (row_id,)
    )


def get_shares(row_id: int) -> int:
    """Given a row ID, return the *shares* value (as an integer)."""
    return int(
        _fetchone(
            "SELECT shares FROM restricted_stock_activity WHERE id = ?", (row_id,)
        )
    )


def get_fair_value(row_id: int) -> float:
    """Given a row ID, return the weighted-average grant-date fair value for that row."""
    return float(
        _fetchone(
            "SELECT fair_value FROM restricted_stock_activity WHERE id = ?", (row_id,)
        )
    )


def compute_ratio(numerator_row_keyword: str, denominator_row_keyword: str) -> float:
    """Compute the ratio of *shares* between two activity rows identified by keywords.

    The function internally resolves the first matching row for each keyword and
    divides the *shares* value of the numerator row by that of the denominator
    row.  It raises a ValueError if either keyword cannot be resolved to a row.
    """
    # Resolve row IDs ---------------------------------------------------------
    num_ids = find_row_ids_by_keyword(numerator_row_keyword)
    den_ids = find_row_ids_by_keyword(denominator_row_keyword)

    if not num_ids:
        raise ValueError(f"No activity row found for keyword: {numerator_row_keyword!r}")
    if not den_ids:
        raise ValueError(f"No activity row found for keyword: {denominator_row_keyword!r}")

    # Use the first match (table ordering deterministic in synthetic DB).
    numerator_id, denominator_id = num_ids[0], den_ids[0]

    # Fetch share counts ------------------------------------------------------
    numerator_shares = get_shares(numerator_id)
    denominator_shares = get_shares(denominator_id)

    if denominator_shares == 0:
        raise ZeroDivisionError("Denominator share count is zero; cannot compute ratio.")

    return numerator_shares / denominator_shares


# ---------------------------------------------------------------------------
# If run as a script, demonstrate basic usage --------------------------------
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Quick demo (not used by evaluation): compute the ratio of granted to vested.
    ratio = compute_ratio("granted", "vested")
    print(f"Demo ratio (granted / vested) = {ratio:.2f}")
