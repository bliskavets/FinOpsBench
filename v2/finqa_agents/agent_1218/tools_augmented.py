"""tools_augmented.py
===================================================
High-level, human-readable helper functions that wrap
SQL queries against the `synthetic_finance.db` SQLite
file produced by `synthetic_db_generator_augmented.py`.
The goal is to expose just enough abstractions for a
language-model agent to retrieve the figures required
for the Devon Energy task, while simultaneously adding
some misleading possibilities that increase overall
reasoning complexity.

PUBLIC TOOLS EXPOSED TO THE AGENT
---------------------------------
1. list_available_metric_names() -> list[str]
     Return alphabetically-sorted names of every
     financial metric present in the database.

2. get_annual_metric_value(metric_name: str, year: int) -> float
     Fetch the *annual* value (in millions USD) for the
     requested metric & year.  Raises if not present.

3. get_quarterly_metric_values(metric_name: str, fiscal_year: int) -> dict[int,float]
     Fetch a mapping {quarter: value}.  Pure distraction
     for this particular benchmark.

4. calculate_ratio(numerator: float, denominator: float, round_to: int = 2) -> float
     Simple arithmetic helper that returns the quotient
     rounded to a configurable number of decimal places.
     Splitting this basic math into a standalone tool
     forces the agent to perform one additional “hop.”

NOTE: All helper/utility functions prefixed with an
underscore are *private* and SHOULD NOT be referenced
by the agent directly (the base agent implementation
will not expose them).
"""
from __future__ import annotations

import sqlite3
from typing import Dict, List

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed via the tool interface)
# ---------------------------------------------------------------------------
DB_PATH: str = "synthetic_finance.db"

def _connect():
    """Context-manager yielding an SQLite connection."""
    return sqlite3.connect(DB_PATH)

def _metric_id_for_name(metric_name: str) -> int | None:
    """Return the primary-key id for a metric name (case-insensitive)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM metrics WHERE lower(name)=lower(?)", (metric_name,)
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_available_metric_names() -> List[str]:
    """Return an alphabetically-sorted list of every metric present."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY lower(name)")
        return [row[0] for row in cur.fetchall()]


def get_annual_metric_value(metric_name: str, year: int) -> float:
    """Retrieve the *annual* value (in millions USD) for a metric.

    Parameters
    ----------
    metric_name : str
        The canonical name, e.g., "operating cash flow".
    year : int
        Four-digit fiscal year.

    Raises
    ------
    ValueError if the metric/year combination does not exist.
    """
    m_id = _metric_id_for_name(metric_name)
    if m_id is None:
        raise ValueError(f"Unknown metric: {metric_name!r}")

    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM annual_financials
            WHERE metric_id = ? AND year = ?
            """,
            (m_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No annual value recorded for metric '{metric_name}' in {year}."
            )
        return float(row[0])


def get_quarterly_metric_values(metric_name: str, fiscal_year: int) -> Dict[int, float]:
    """Return a dict {quarter: value} for the specified year.

    *This tool is NOT required to solve the benchmark task, but its
    presence increases the search space and could distract an agent*.
    """
    m_id = _metric_id_for_name(metric_name)
    if m_id is None:
        raise ValueError(f"Unknown metric: {metric_name!r}")

    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, value FROM quarterly_financials
            WHERE metric_id = ? AND fiscal_year = ?
            ORDER BY quarter
            """,
            (m_id, fiscal_year),
        )
        rows = cur.fetchall()
        return {int(q): float(v) for q, v in rows}


def calculate_ratio(numerator: float, denominator: float, round_to: int = 2) -> float:
    """Return (numerator / denominator) rounded to *round_to* decimal places.

    A separate tool for division encourages agents to plan multi-step
    calls (fetch-data → fetch-data → compute-ratio).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator supplied to calculate_ratio is 0.")
    raw = numerator / denominator
    return round(raw, round_to)
