"""tools_augmented.py

A richer collection of tools that allow an LLM agent to query the augmented
synthetic finance database created by `synthetic_db_generator_augmented.py`.
Only high-level, human readable helpers are exposed; there is **no** direct SQL
access.  A few additional (distracting) helpers are provided so that finding the
shortest reasoning chain is non-trivial.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple

# -----------------------------------------------------------------------------
# Internal helpers (NOT intended to be used directly by an agent) -------------
# -----------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")


def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Database file '{path}' not found. Did you run the DB generator?"
        )
    # `detect_types=sqlite3.PARSE_DECLTYPES` would be overkill here; default is fine
    return sqlite3.connect(path)


def _fetch_one(cur: sqlite3.Cursor, query: str, params: Tuple) -> Tuple:
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not present in synthetic DB.")
    return row


# -----------------------------------------------------------------------------
# Public tools that an agent may use ------------------------------------------
# -----------------------------------------------------------------------------


def list_all_segments() -> List[str]:
    """Return a list of all business segment names present in the database."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_metrics_for_segment(segment: str) -> List[str]:
    """Return all financial metrics available for the given segment."""
    conn = _get_conn()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT DISTINCT m.name
        FROM financials f
        JOIN segments s ON f.segment_id = s.id
        JOIN metrics  m ON f.metric_id  = m.id
        WHERE s.name = ?
        ORDER BY m.name;
        """,
        (segment,),
    )
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def get_available_years_for_metric(segment: str, metric: str) -> List[int]:
    """Return a sorted list of fiscal years for which the metric is recorded."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT f.fiscal_year
        FROM financials f
        JOIN segments s ON f.segment_id = s.id
        JOIN metrics  m ON f.metric_id  = m.id
        WHERE s.name = ? AND m.name = ?
        ORDER BY f.fiscal_year;
        """,
        (segment, metric),
    )
    years = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    return years


def get_metric_value(segment: str, metric: str, year: int) -> float:
    """Obtain the numeric value (in millions of USD) for the specified trio."""
    conn = _get_conn()
    cur = conn.cursor()
    value = _fetch_one(
        cur,
        """
        SELECT f.value_millions
        FROM financials f
        JOIN segments s ON f.segment_id = s.id
        JOIN metrics  m ON f.metric_id  = m.id
        WHERE s.name = ? AND m.name = ? AND f.fiscal_year = ?;
        """,
        (segment, metric, year),
    )[0]
    conn.close()
    return float(value)


def calculate_growth_rate(previous_value: float, current_value: float, precision: int = 1) -> str:
    """Return percentage growth from *previous* to *current* as a formatted string."""
    if previous_value == 0:
        raise ValueError("Cannot compute growth rate from a zero baseline.")
    growth = (current_value - previous_value) / previous_value * 100.0
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(round(growth, precision))


# ------------------------------ Distractor tools -----------------------------
# These helpers expose information that is *not* needed for answering the main
# question but make the environment noisier and the path to the answer longer.
# -----------------------------------------------------------------------------


def list_contract_awards(segment: str, year: Optional[int] = None) -> List[Tuple[str, float]]:
    """Return a list of (contract_name, award_value_billion) for given filters.

    If *year* is None, return contracts across all years for that segment.
    """
    conn = _get_conn()
    cur = conn.cursor()
    if year is None:
        cur.execute(
            """
            SELECT c.contract_name, c.award_value_billion
            FROM contract_awards c
            JOIN segments s ON c.segment_id = s.id
            WHERE s.name = ?
            ORDER BY c.award_year;
            """,
            (segment,),
        )
    else:
        cur.execute(
            """
            SELECT c.contract_name, c.award_value_billion
            FROM contract_awards c
            JOIN segments s ON c.segment_id = s.id
            WHERE s.name = ? AND c.award_year = ?
            ORDER BY c.contract_name;
            """,
            (segment, year),
        )
    rows = cur.fetchall()
    conn.close()
    return [(row[0], float(row[1])) for row in rows]


def get_total_award_value(segment: str, year: Optional[int] = None) -> float:
    """Return the aggregate value (in billions) of all contract awards.

    Serves absolutely no purpose for the operating-income question but might
    entice a less disciplined agent to waste tool calls.
    """
    awards = list_contract_awards(segment, year)
    return round(sum(val for _, val in awards), 2)
