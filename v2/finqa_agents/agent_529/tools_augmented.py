"""
 tools_augmented.py
 -------------------
 A richer, more granular tool set that operates on the *augmented* synthetic
 database produced by `synthetic_db_generator_augmented.py`.

 The idea is to expose small, composable utilities so that an agent must chain
 several tool calls in order to arrive at the final answer.  Some additional
 helper tools are provided which are *not* required for the golden solution and
 may act as potential distractions.
"""

from __future__ import annotations

import sqlite3
from typing import List, Literal, Tuple, Union

# ---------------------------------------------------------------------------
# Configuration / Low-level helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _query_one(sql: str, params: Tuple) -> Union[float, str, None]:
    """Run a query that should return a single scalar value (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _query_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Fetch *all* rows for the given SQL statement."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – these are the functions the agent can call
# ---------------------------------------------------------------------------

def list_series_names_by_category(category: str) -> List[str]:
    """Return every series name that belongs to *category* (e.g., "equity")."""
    sql = "SELECT name FROM financial_series WHERE category = ? ORDER BY name;"
    rows = _query_all(sql, (category,))
    return [r[0] for r in rows]


def map_ticker_to_series_name(
    ticker: Literal["citi", "sp500", "sp_financials"]
) -> str:
    """Small lookup from a friendly *ticker* label to the canonical series name."""
    mapping = {
        "citi": "CITI_TOTAL_RETURN",
        "sp500": "SP500_TOTAL_RETURN",
        "sp_financials": "SP_FINANCIALS_TOTAL_RETURN",
    }
    if ticker not in mapping:
        raise ValueError(f"Unknown ticker '{ticker}'.")
    return mapping[ticker]


def get_year_end_value(series_name: str, year: int) -> float:
    """Return the value of *series_name* on the last available trading day of *year*.

    The function inspects the calendar dimension table and picks the latest
    (highest day number) December observation for the requested year."""
    # Resolve IDs ----------------------------------------------------------------
    sql_series_id = "SELECT series_id FROM financial_series WHERE name = ?"
    series_id = _query_one(sql_series_id, (series_name,))
    if series_id is None:
        raise ValueError(f"Series '{series_name}' not found.")

    # Pick the date_id that satisfies (year == ?) AND (month == 12) with max(day)
    sql_date = (
        "SELECT date_id FROM calendar_dates "
        "WHERE year = ? AND month = 12 ORDER BY day DESC LIMIT 1;"
    )
    date_id = _query_one(sql_date, (year,))
    if date_id is None:
        raise ValueError(f"No December observations for year {year}.")

    # Retrieve the value ---------------------------------------------------------
    sql_val = (
        "SELECT value FROM series_values "
        "WHERE series_id = ? AND date_id = ?;"
    )
    val = _query_one(sql_val, (series_id, date_id))
    if val is None:
        raise ValueError(
            f"No value for series '{series_name}' on chosen year-end date of {year}."
        )
    return float(val)


def compute_difference(minuend: float, subtrahend: float) -> float:
    """Return *minuend* − *subtrahend*. (Named to emphasise order.)"""
    return minuend - subtrahend


def compute_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator*. Raises if denominator == 0."""
    if denominator == 0:
        raise ZeroDivisionError("Attempted division by zero when computing ratio.")
    return numerator / denominator

# ---------------------------------------------------------------------------
# Extra / distracting tools (not required for the optimal plan)
# ---------------------------------------------------------------------------

def list_calendar_dates_for_year(year: int) -> List[str]:
    """Return every calendar date string that belongs to *year* (unsorted)."""
    sql = "SELECT date_text FROM calendar_dates WHERE year = ?;"
    rows = _query_all(sql, (year,))
    return [r[0] for r in rows]


def get_random_macro_indicator(year: int) -> float:
    """Return a made-up macroeconomic indicator for *year* (pure distraction)."""
    # Deterministic-ish fake value so calls are reproducible.
    return (year * 13) % 97 + 42.0
