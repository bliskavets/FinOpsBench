import sqlite3
from typing import List, Dict, Any
from pathlib import Path

"""
Tools for the *augmented* synthetic finance database (synthetic_finance.db).
These helpers intentionally provide information in small, composable pieces so
that answering the final question requires multiple tool invocations.

Database recap (see synthetic_db_generator_augmented.py):
--------------------------------------------------------
1. years (year_id PK, calendar_year UNIQUE)
2. option_metrics (metric_id PK, year_id FK → years, option_type, metric_name, metric_value)

Only a subset of the data in the database is actually required for the target
question, but the tools expose a broader surface area to increase the
solution-space for agentic exploration.
"""

###########################################################################
# Internal helpers (NOT exposed as tools)                                 #
###########################################################################

DB_PATH = Path("synthetic_finance.db")


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database '{DB_PATH}' not found. Make sure the DB generator has been executed."
        )
    # Using row_factory allows column access by name – convenient for Dict returns
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


###########################################################################
# Public tools                                                            #
###########################################################################

def list_calendar_years() -> List[int]:
    """Return every calendar year present in the database (ascending order)."""
    conn = _connect()
    try:
        cur = conn.execute("SELECT calendar_year FROM years ORDER BY calendar_year;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_option_types_for_year(year: int) -> List[str]:
    """List every distinct option_type stored for a given calendar year."""
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT DISTINCT option_type
            FROM option_metrics AS m
            JOIN years        AS y  ON y.year_id = m.year_id
            WHERE y.calendar_year = ?
            ORDER BY option_type;
            """,
            (year,),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"No metrics found for year {year}.")
        return [row[0] for row in rows]
    finally:
        conn.close()


def fetch_metric(year: int, option_type: str, metric_name: str) -> float:
    """Retrieve *one* numeric metric for a given (year, option_type, metric_name).

    Examples
    --------
    • fetch_metric(2005, "exercisable", "weighted_avg_price") → 56.58
    • fetch_metric(2007, "outstanding", "shares")           → 10496000 (example)
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT metric_value
              FROM option_metrics AS m
              JOIN years        AS y ON y.year_id = m.year_id
             WHERE y.calendar_year = ?
               AND m.option_type   = ?
               AND m.metric_name   = ?;
            """,
            (year, option_type, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' for option_type '{option_type}' in year {year} not found."
            )
        return float(row[0])
    finally:
        conn.close()


def get_weighted_avg_price(year: int, option_type: str = "exercisable") -> float:
    """Convenience wrapper that returns the weighted-average exercise price for a given year.
    Defaults to *exercisable* option type because that is what the target question
    is about. The agent may still override `option_type` explicitly.
    """
    return fetch_metric(year, option_type, "weighted_avg_price")


def get_total_shares(year: int, option_type: str = "exercisable") -> int:
    """Another convenience wrapper returning the number of shares (as int)."""
    return int(fetch_metric(year, option_type, "shares"))


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of the list rounded to two decimals."""
    if not values:
        raise ValueError("'values' list cannot be empty.")
    return round(sum(values) / len(values), 2)

###########################################################################
# Distractor tools (not required but available)                            #
###########################################################################

def get_intrinsic_value(year: int, option_type: str = "exercisable") -> float:
    """Return the intrinsic value metric (may or may not exist for every year)."""
    return fetch_metric(year, option_type, "intrinsic_value")


def list_metric_names(year: int, option_type: str) -> List[str]:
    """Return all metric names recorded for the specific (year, option_type)."""
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT DISTINCT metric_name
              FROM option_metrics AS m
              JOIN years y ON y.year_id = m.year_id
             WHERE y.calendar_year = ? AND m.option_type = ?
            ORDER BY metric_name;
            """,
            (year, option_type),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"No metrics available for ({year}, '{option_type}').")
        return [row[0] for row in rows]
    finally:
        conn.close()
