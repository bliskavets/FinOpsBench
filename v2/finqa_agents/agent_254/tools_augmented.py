"""tools_augmented.py
A richer toolbox for the augmented synthetic finance database.
All public-facing callables are considered tools that can be invoked by an
agent.  Internal helpers are prefixed with an underscore and are *not*
intended to be called directly by the agent.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"  # path that synthetic_db_generator_augmented.py writes to

# ---------------------------------------------------------------------------
# Internal helpers (NOT tools)
# ---------------------------------------------------------------------------

def _connect():
    """Return a new SQLite connection using row factory for dict-like access."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _get_metric_id(metric_name: str) -> Optional[int]:
    """Translate metric canonical string -> primary-key id (or None if missing)."""
    with _connect() as con:
        cur = con.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        return None if row is None else row["id"]


def _get_year_id(year: int) -> Optional[int]:
    with _connect() as con:
        cur = con.execute("SELECT id FROM years WHERE year = ?;", (year,))
        row = cur.fetchone()
        return None if row is None else row["id"]

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------


def get_metric_description(metric_name: str) -> str:
    """Return a human-readable description for a metric key.

    This is primarily informational and can help an agent to pick the
    appropriate metric when several sound similar.
    """
    with _connect() as con:
        cur = con.execute(
            "SELECT description FROM metrics WHERE name = ?;", (metric_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in database.")
        return row["description"]


def list_all_metrics() -> List[str]:
    """Return a list of all canonical metric names stored in the database."""
    with _connect() as con:
        cur = con.execute("SELECT name FROM metrics ORDER BY name;")
        return [r["name"] for r in cur.fetchall()]


def get_available_years_for_metric(metric_name: str) -> List[int]:
    """Return every fiscal year for which the given metric is available."""
    metric_id = _get_metric_id(metric_name)
    if metric_id is None:
        raise ValueError(f"Metric '{metric_name}' not found.")

    with _connect() as con:
        cur = con.execute(
            """
            SELECT y.year
            FROM metric_values mv
            JOIN years y ON y.id = mv.year_id
            WHERE mv.metric_id = ?
            ORDER BY y.year;
            """,
            (metric_id,),
        )
        return [row["year"] for row in cur.fetchall()]


def get_consolidated_metric_value(year: int, metric_name: str) -> int:
    """Fetch the consolidated (company-wide) value for a metric in a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2008).
    metric_name : str
        Canonical metric name as stored in `metrics.name`.

    Returns
    -------
    int
        The recorded value in millions of U.S. dollars.
    """
    metric_id = _get_metric_id(metric_name)
    if metric_id is None:
        raise ValueError(
            f"Metric '{metric_name}' does not exist. Use list_all_metrics() to see options."
        )

    year_id = _get_year_id(year)
    if year_id is None:
        raise ValueError(f"Year {year} is not present in the database.")

    with _connect() as con:
        cur = con.execute(
            """
            SELECT value_millions
              FROM metric_values
             WHERE year_id   = ?
               AND metric_id = ?;
            """,
            (year_id, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value recorded for metric '{metric_name}' in fiscal year {year}."
            )
        return row["value_millions"]


def get_segment_metric_value(segment_name: str, year: int, metric_name: str) -> int:
    """Return the value of a metric for a specific geographical segment.

    This tool is *not* required to solve the current task but exists as a
    realistic distraction mirroring how real financial data sets are often
    organised.
    """
    metric_id = _get_metric_id(metric_name)
    if metric_id is None:
        raise ValueError(f"Metric '{metric_name}' not found.")

    with _connect() as con:
        cur = con.execute("SELECT id FROM segments WHERE name = ?;", (segment_name,))
        seg = cur.fetchone()
        if seg is None:
            raise ValueError(f"Segment '{segment_name}' does not exist.")
        segment_id = seg["id"]

    year_id = _get_year_id(year)
    if year_id is None:
        raise ValueError(f"Year {year} not found.")

    with _connect() as con:
        cur = con.execute(
            """
            SELECT value_millions
              FROM segment_metric_values
             WHERE segment_id = ?
               AND year_id    = ?
               AND metric_id  = ?;
            """,
            (segment_id, year_id, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value for metric '{metric_name}' in {segment_name} segment during {year}."
            )
        return row["value_millions"]


def calculate_delta(value_later_period: int, value_earlier_period: int) -> int:
    """Simple arithmetic helper that returns *value_later_period – value_earlier_period*."""
    return value_later_period - value_earlier_period
