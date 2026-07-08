"""
Augmented Tools – tools_augmented.py
------------------------------------
A richer set of helper functions that sit on top of the **augmented** SQLite
schema created by `synthetic_db_generator_augmented.py`.

The API surface is deliberately larger than in the minimal environment so that
an agent must perform tool selection and multi-step reasoning.  Some utilities
are useful but **not necessary** for answering the target question; they exist
only to increase the search space.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed as tools) – handling the DB connection
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:
    """Return a read-only connection to the local SQLite database."""
    return sqlite3.connect(_DB_PATH.as_posix(), check_same_thread=False)

# ---------------------------------------------------------------------------
# Public tool functions – every function below is meant to be callable by an
# agentic model through the ToolCallingAgent API.
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all distinct years for which *any* exposure data exists."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM derivative_exposures ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def list_rating_categories(year: Optional[int] = None) -> List[str]:
    """Return rating buckets.  If `year` given, restrict to that year."""
    conn = _connect()
    cur = conn.cursor()
    if year is None:
        cur.execute(
            """
            SELECT DISTINCT rc.description
            FROM rating_categories rc
            JOIN derivative_exposures de ON de.rating_category_id = rc.id
            ORDER BY rc.description
            """
        )
    else:
        cur.execute(
            """
            SELECT DISTINCT rc.description
            FROM rating_categories rc
            JOIN derivative_exposures de ON de.rating_category_id = rc.id
            WHERE de.year = ?
            ORDER BY rc.description
            """,
            (year,),
        )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_exposure_metrics() -> List[str]:
    """Return the canonical metric names available (e.g. 'net_all_collateral')."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM exposure_metrics ORDER BY name")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def get_exposure_value(rating_category: str, metric_name: str, year: int) -> Optional[float]:
    """Retrieve a single exposure value (in *millions* USD).

    If the combination does not exist, None is returned.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT de.exposure_value
        FROM derivative_exposures       de
        JOIN rating_categories          rc ON rc.id = de.rating_category_id
        JOIN exposure_metrics           em ON em.id = de.metric_id
        WHERE rc.description = ?
          AND em.name         = ?
          AND de.year         = ?
        LIMIT 1
        """,
        (rating_category, metric_name, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Arithmetic / analytics helpers – only one is required for the target task.
# ---------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return *numerator / denominator* rounded to the desired precision."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero.")
    return round(numerator / denominator, precision)

# ---------------------------------------------------------------------------
# Additional (distractor) utilities – **not needed** for the main question but
# included to enlarge the toolset.
# ---------------------------------------------------------------------------

def convert_millions_to_billions(value_in_millions: float, precision: int = 3) -> float:
    """Convert a value expressed in millions of USD to billions of USD."""
    return round(value_in_millions / 1_000, precision)


def average_exposure(
    rating_category: str,
    metric_name: str,
    start_year: int,
    end_year: int,
) -> Optional[float]:
    """Return the average exposure across a year span (inclusive).

    Returns None if no rows fall into the range.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(de.exposure_value)
        FROM derivative_exposures de
        JOIN rating_categories  rc ON rc.id = de.rating_category_id
        JOIN exposure_metrics   em ON em.id = de.metric_id
        WHERE rc.description = ?
          AND em.name         = ?
          AND de.year BETWEEN ? AND ?
        """,
        (rating_category, metric_name, start_year, end_year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row and row[0] is not None else None


def top_categories_by_exposure(year: int, metric_name: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the `top_n` rating buckets for a given year/metric ordered by exposure."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rc.description, de.exposure_value
        FROM derivative_exposures de
        JOIN rating_categories rc ON rc.id = de.rating_category_id
        JOIN exposure_metrics  em ON em.id = de.metric_id
        WHERE de.year = ? AND em.name = ?
        ORDER BY de.exposure_value DESC
        LIMIT ?
        """,
        (year, metric_name, top_n),
    )
    rows = cur.fetchall()
    conn.close()
    return [(desc, val) for desc, val in rows]
