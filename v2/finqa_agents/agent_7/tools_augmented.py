"""tools_augmented.py
================================================
Utility layer ("tools") that provides controlled, high-level access to the
augmented synthetic SQLite database produced by
`synthetic_db_generator_augmented.py`.

The goal is to expose **several focused helpers** that – when combined – make
it possible (but not trivial) for an agent to retrieve the two numeric values
needed to answer the question:

    In 2019 what was the percent of the net earnings to the net cash provided
    by operating activities?

The tools have been intentionally designed so that no *single* call returns
the final ratio; at least two hops are necessary (discover metric → fetch ID →
get amount → compute percentage).
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Union

# ---------------------------------------------------------------------------
# Database location & bootstrap                                               
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

# We import the DB generator in order to lazily create the database if it is
# missing.  This avoids hard failures in fresh execution environments.
try:
    import synthetic_db_generator_augmented as _dbgen  # type: ignore
except ImportError:  # pragma: no cover
    _dbgen = None  # type: ignore


def _ensure_db_exists():
    """(Re)build the augmented database if it is absent or incomplete."""

    def _schema_ok(conn: sqlite3.Connection) -> bool:
        # We just check that the key tables exist.
        for table in ("categories", "metrics", "fiscal_data"):
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?;",
                (table,),
            )
            if cur.fetchone() is None:
                return False
        return True

    if not _DEFAULT_DB_PATH.exists():
        pass  # needs creation
    else:
        conn = sqlite3.connect(str(_DEFAULT_DB_PATH))
        try:
            if _schema_ok(conn):
                return  # All good
        finally:
            conn.close()
    # Build afresh
    if _dbgen is None:
        raise RuntimeError("Augmented DB generator could not be imported.")
    _dbgen.build_database(_DEFAULT_DB_PATH)


# Make sure the database is present *before* any query runs.
_ensure_db_exists()


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)                                     
# ---------------------------------------------------------------------------

def _conn_ro(db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a read-only SQLite connection (foreign keys enforced)."""
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetchone(query: str, params=()):
    conn = _conn_ro()
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetchall(query: str, params=()):
    conn = _conn_ro()
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
#                      Public – agent-callable tools                          
# ---------------------------------------------------------------------------

# NOTE: Each function below **acts as a tool**.  Short docstrings serve as the
# natural-language description consumed by an LLM-based agent.


def search_metrics_by_keyword(keyword: str) -> List[str]:
    """Return the list of metric names whose name contains *keyword* (case-insensitive)."""
    rows = _fetchall(
        """
        SELECT metric_name
        FROM metrics
        WHERE LOWER(metric_name) LIKE '%' || LOWER(?) || '%'
        ORDER BY metric_name COLLATE NOCASE;
        """,
        (keyword,),
    )
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Return the internal identifier of *metric_name* (exact match, case-insensitive)."""
    row = _fetchone(
        "SELECT metric_id FROM metrics WHERE LOWER(metric_name) = LOWER(?);", (metric_name,)
    )
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


def get_amount_for_metric(metric_id: int, fiscal_year: int) -> float:
    """Return *amount_millions* for the metric identified by *metric_id* in *fiscal_year*."""
    row = _fetchone(
        """
        SELECT amount_millions
        FROM fiscal_data
        WHERE metric_id = ? AND fiscal_year = ?;
        """,
        (metric_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"No fiscal data for metric_id={metric_id} in year {fiscal_year}.")
    return float(row[0])


def calculate_percentage(numerator: float, denominator: float, rounding: int = 1) -> str:
    """Return `numerator / denominator * 100` formatted with *rounding* decimals and a % sign."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero in percentage calculation.")
    pct = (numerator / denominator) * 100
    fmt = f"{{:.{rounding}f}}%"
    return fmt.format(pct)


# -------------------- Supplementary / distractor tools --------------------


def list_metrics_in_category(category_name: str) -> List[str]:
    """Return all metric names that belong to *category_name* (exact match, case-insensitive)."""
    rows = _fetchall(
        """
        SELECT m.metric_name
        FROM metrics m
        JOIN categories c ON m.category_id = c.category_id
        WHERE LOWER(c.category_name) = LOWER(?)
        ORDER BY m.metric_name COLLATE NOCASE;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_average_amount_for_category(category_name: str, fiscal_year: int) -> float:
    """Return the average amount (in millions) of **all** metrics within *category_name* for *fiscal_year*.
    Primarily provided as a potential distractor; not needed for the main task."""
    row = _fetchone(
        """
        SELECT AVG(fd.amount_millions)
        FROM fiscal_data fd
        JOIN metrics m  ON fd.metric_id = m.metric_id
        JOIN categories c ON m.category_id = c.category_id
        WHERE LOWER(c.category_name) = LOWER(?)
          AND fd.fiscal_year = ?;
        """,
        (category_name, fiscal_year),
    )
    if row is None or row[0] is None:
        raise ValueError("No data found for category/year combination.")
    return float(row[0])
