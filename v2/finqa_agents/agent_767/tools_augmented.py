"""tools_augmented.py
--------------------------------------------------
A richer collection of helper functions ("tools") that an autonomous agent
can invoke to reason over the augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

Each public function is intentionally small-grained so that an agent has to
compose several calls to arrive at the final answer.  Some tools are useful,
while others are red-herrings that expose additional – but irrelevant – pieces
of information.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a new SQLite connection (caller must close)."""
    return sqlite3.connect(db_path or DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools likely to be useful for answering the question
# ---------------------------------------------------------------------------

def get_month_id(month_name: str) -> int:
    """Return the internal numeric id assigned to a given month name (case-insensitive)."""
    row = _fetch_one(
        "SELECT id FROM months WHERE LOWER(name) = LOWER(?)", (month_name,)
    )
    if row is None:
        raise ValueError(f"Month not found: {month_name}")
    return int(row[0])


def get_month_name(month_id: int) -> str:
    """Reverse lookup of a month id to its canonical name."""
    row = _fetch_one("SELECT name FROM months WHERE id = ?", (month_id,))
    if row is None:
        raise ValueError(f"No month with id {month_id}")
    return str(row[0])


def get_quarter_of_month(month_name: str) -> int:
    """Return the fiscal quarter (1-4) in which the provided month occurs."""
    row = _fetch_one(
        "SELECT quarter FROM months WHERE LOWER(name) = LOWER(?)", (month_name,)
    )
    if row is None:
        raise ValueError(f"Month not found: {month_name}")
    return int(row[0])


def get_monthly_shares_purchased_thousands(month_name: str, year: int) -> int:
    """Return shares repurchased (thousands) for the `month_name` in a given `year`."""
    month_id = get_month_id(month_name)
    row = _fetch_one(
        """
        SELECT shares_purchased_thousands
        FROM repurchase_summary
        WHERE month_id = ? AND year = ?
        """,
        (month_id, year),
    )
    if row is None:
        raise ValueError(f"No repurchase data for {month_name} {year}")
    return int(row[0])


def list_month_ids_in_quarter(quarter: int) -> List[int]:
    """Return ordered list of month ids that belong to a given quarter (1-4)."""
    rows = _fetch_all(
        "SELECT id FROM months WHERE quarter = ? ORDER BY month_num", (quarter,)
    )
    return [int(r[0]) for r in rows]


def get_quarter_total_shares_thousands(year: int, quarter: int) -> int:
    """Return the total shares repurchased (thousands) in `year`/`quarter`.

    The value comes from the pre-computed `quarter_aggregates` table.
    """
    row = _fetch_one(
        """
        SELECT total_shares_thousands
        FROM quarter_aggregates
        WHERE year = ? AND quarter = ?
        """,
        (year, quarter),
    )
    if row is None:
        raise ValueError(f"No aggregate row for {year} Q{quarter}")
    return int(row[0])


# ---------------------------------------------------------------------------
# Auxiliary / potentially distracting tools
# ---------------------------------------------------------------------------

def list_all_repurchase_program_codes() -> List[str]:
    """Return all active/archived share repurchase program codes (noise)."""
    rows = _fetch_all("SELECT program_code FROM repurchase_programs", ())
    return [str(r[0]) for r in rows]


def get_repurchase_program_details(program_code: str) -> Tuple[str, str, int]:
    """Return (start_date, end_date, max_shares_millions) for a program code (noise)."""
    row = _fetch_one(
        """
        SELECT start_date, end_date, max_shares_millions
        FROM repurchase_programs
        WHERE program_code = ?
        """,
        (program_code,),
    )
    if row is None:
        raise ValueError(f"Program {program_code} not recognised")
    start, end, max_m = row
    return str(start), str(end), int(max_m)


def sum_monthly_shares_for_month_ids(year: int, month_ids: List[int]) -> int:
    """Utility aggregator: sum shares repurchased for the given list of month ids."""
    if not month_ids:
        return 0
    placeholders = ",".join("?" * len(month_ids))
    params = [year] + month_ids
    query = (
        f"SELECT SUM(shares_purchased_thousands) FROM repurchase_summary "
        f"WHERE year = ? AND month_id IN ({placeholders})"
    )
    row = _fetch_one(query, tuple(params))
    return int(row[0]) if row and row[0] is not None else 0


def calculate_percentage(part: int, whole: int, decimals: int = 1) -> float:
    """Pure-Python helper exposed as a tool so the agent can compute ratios."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    return round(part / whole * 100, decimals)
