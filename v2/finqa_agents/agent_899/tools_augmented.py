"""tools_augmented.py
-------------------------------------------------
High-level, human-readable helper functions ("tools") that wrap SQL queries
against the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Each public function is intended to be callable by an LLM-style agent.  No tool
exposes raw SQL or generic "run arbitrary query" capabilities – the surface is
limited to semantically meaningful operations.

The API is deliberately decomposed so that an agent must perform **multiple**
invocations to obtain the final answer (e.g. lookup → IDs → rate → maths).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ro_conn():
    """Return a read-only SQLite connection to the augmented database."""
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public Tools – usable by the agent
# ---------------------------------------------------------------------------

def find_metric_ids_by_keyword(keyword: str) -> List[int]:
    """Return a list of *metric IDs* whose *metric_name* contains the provided
    keyword (case-insensitive).

    Example
    -------
    ids = find_metric_ids_by_keyword("gaap")
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT id FROM metrics
            WHERE LOWER(metric_name) LIKE '%' || LOWER(?) || '%';
            """,
            (keyword,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_name(metric_id: int) -> str:
    """Given a *metric_id*, return its human-readable *metric_name*. Useful for
    disambiguation after a fuzzy search.
    """
    with _ro_conn() as conn:
        cur = conn.execute("SELECT metric_name FROM metrics WHERE id = ?;", (metric_id,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"metric_id {metric_id} not found.")
    return row[0]


def get_year_id(year: int) -> int:
    """Translate a calendar year (e.g. 2017) into the corresponding surrogate
    *year_id* used in the database.
    """
    with _ro_conn() as conn:
        cur = conn.execute("SELECT id FROM years WHERE year = ?;", (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not present in DB.")
    return row[0]


def get_rate_for_metric_year(metric_id: int, year_id: int) -> float:
    """Return the *numeric percentage* (e.g. 40.1) stored for the given
    (metric_id, year_id) combination.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT rate FROM metric_rates
            WHERE metric_id = ? AND year_id = ?;
            """,
            (metric_id, year_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No rate found for metric_id={metric_id} and year_id={year_id}."
        )
    return float(row[0])


def compute_percentage_point_difference(a: float, b: float, decimals: int = 1) -> str:
    """Return the formatted *percentage-point* difference `a − b` with the given
    precision, appending the percent symbol (e.g. "9.3%").
    """
    diff = round(a - b, decimals)
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(diff)


# ---------------------------------------------------------------------------
# Distractor / auxiliary tools (not needed for the optimal plan, but plausible)
# ---------------------------------------------------------------------------

def list_all_metrics() -> List[Tuple[int, str]]:
    """Return a list of `(metric_id, metric_name)` for *all* metrics in the DB.
    Provides a broad, potentially distracting view of available data.
    """
    with _ro_conn() as conn:
        rows = conn.execute("SELECT id, metric_name FROM metrics;").fetchall()
    return rows


def get_rates_for_metric(metric_id: int) -> List[Tuple[int, float]]:
    """Return a list of `(year, rate)` pairs for the provided metric across all
    years. Useful, but returns more data than needed, increasing the chance of
    confusion if mis-used.
    """
    query = """
        SELECT y.year, mr.rate
        FROM metric_rates AS mr
        JOIN years AS y ON y.id = mr.year_id
        WHERE mr.metric_id = ?
        ORDER BY y.year;
    """
    with _ro_conn() as conn:
        rows = conn.execute(query, (metric_id,)).fetchall()
    return [(int(year), float(rate)) for year, rate in rows]
