"""tools_augmented.py
--------------------------------------------------------------------
Toolkit (augmented version) for the HR-Solutions synthetic environment.
These helpers expose *only business‐logic abstractions* – never raw SQL.
An agent is expected to discover how to chain them in order to answer
questions about consolidated revenue, operating metrics, FX-rates, etc.
The central difficulty is that consolidated revenue is *not* stored in a
single row; it must be reconstructed from segment-level rows.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _ro_conn():
    """Return a read-only SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Revenue-oriented tools (needed to answer the task)
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return the names of all business segments recorded in the DB."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_segment_revenue(year: int, segment_name: str) -> float:
    """Return the revenue for *segment_name* in *year*.

    If no revenue entry exists, the function returns 0.0.  This lets an
    agent blindly iterate over segments without first checking existence.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sr.revenue
            FROM segment_revenue sr
                 JOIN segments s ON s.segment_id = sr.segment_id
            WHERE sr.year = ? AND s.name = ?;
            """,
            (year, segment_name),
        )
        row = cur.fetchone()
        return float(row[0]) if row else 0.0


def compute_total_revenue(year: int) -> float:
    """Sum *all* segment revenues for the specified fiscal year."""
    segments = list_business_segments()
    return sum(get_segment_revenue(year, seg) for seg in segments)


# ---------------------------------------------------------------------------
# Generic math/formatting helpers
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change (new − old) / old * 100, rounded to 1 decimal."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero – cannot compute change.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, 1)


def format_as_percentage(value: float) -> str:
    """Return a string like "66.6%" with one decimal place."""
    return f"{round(value, 1)}%"


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required to solve current task)
# ---------------------------------------------------------------------------

def get_operating_metric(year: int, metric_name: str) -> Optional[float]:
    """Fetch an operating metric (e.g. operating_margin) for a given year."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM operating_metrics WHERE year = ? AND metric_name = ?;",
            (year, metric_name),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def get_fx_rate(date: str, currency: str) -> Optional[float]:
    """Retrieve the FX rate to USD for *currency* on *date* (YYYY-MM-DD)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rate_to_usd FROM fx_rates WHERE date = ? AND currency = ?;",
            (date, currency),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
