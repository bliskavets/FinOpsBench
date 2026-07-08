"""tools_augmented.py – Public tool layer exposed to the agent for the *augmented* synthetic
SQLite database that was created by `synthetic_db_generator_augmented.py`.

Each function is a small, well-scoped utility that an agent can compose to
answer questions about cumulative shareholder return and other metrics.

The schema (refresher):
    companies(id, symbol, series_letter, company_name)
    return_metrics(company_id, date, metric_type, value)
    calendar_dim(date, year, quarter, month, is_year_end)

IMPORTANT:  Agents are *not* given raw SQL access – they have to rely on the
abstractions defined below.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Constants / Helpers --------------------------------------------------------
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _open_conn() -> sqlite3.Connection:  # internal helper
    """Return a read-only SQLite connection to the finance DB."""
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Discovery helpers – allow the agent to explore the DB in a controlled way.
# ---------------------------------------------------------------------------

def list_all_symbols() -> List[str]:
    """Return every ticker symbol that exists in the *companies* table."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT symbol FROM companies ORDER BY symbol")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_series_letters() -> List[str]:
    """Return every distinct series letter that is present (e.g. ['A', 'B', ...])."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT series_letter FROM companies WHERE series_letter IS NOT NULL")
        rows = cur.fetchall()
    return sorted(r[0] for r in rows)


def get_symbols_for_series_letter(letter: str) -> List[str]:
    """Given a series letter (case-insensitive) return all matching ticker symbols.
    Example: 'B' -> ['DISCB']
    """
    letter = letter.strip().upper()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT symbol FROM companies WHERE series_letter = ? ORDER BY symbol",
            (letter,),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"Unknown or unused series letter '{letter}'.")
    return [r[0] for r in rows]


def get_company_id(symbol: str) -> int:
    """Return the internal *companies.id* for a given ticker symbol."""
    symbol = symbol.strip().upper()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE symbol = ?", (symbol,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Symbol '{symbol}' not found in companies table.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Metric-level access (the information that REALLY matters) ------------------
# ---------------------------------------------------------------------------

def list_metric_types() -> List[str]:
    """Return the names of all numeric metric types stored in *return_metrics*."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT metric_type FROM return_metrics ORDER BY metric_type")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_metric_value_by_company(company_id: int, metric_type: str, date: str) -> float:
    """Low-level accessor that fetches the *value* for a given company / metric / date.
    The agent first has to resolve *company_id* via `get_company_id` which adds an
    extra hop to the reasoning chain.
    """
    metric_type = metric_type.strip().upper()
    date = date.strip()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM return_metrics
            WHERE company_id = ? AND metric_type = ? AND date = ?
            """,
            (company_id, metric_type, date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value found for company_id={company_id}, metric_type='{metric_type}', date='{date}'."
        )
    return float(row[0])


def get_metric_value(symbol: str, metric_type: str, date: str) -> float:
    """Convenience wrapper around `get_metric_value_by_company` that works with symbols."""
    cid = get_company_id(symbol)
    return get_metric_value_by_company(cid, metric_type, date)


# ---------------------------------------------------------------------------
# Calendar helpers – mostly distraction but can also be useful --------------
# ---------------------------------------------------------------------------

def list_year_end_dates(year: int) -> List[str]:
    """Return the list of dates in calendar_dim marked as *is_year_end* for a year.
    For sanity it will normally return exactly one date: YYYY-12-31.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT date FROM calendar_dim WHERE year = ? AND is_year_end = 1 ORDER BY date",
            (year,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Financial math utilities ---------------------------------------------------
# ---------------------------------------------------------------------------

def calculate_percentage_change(start_value: float, end_value: float, precision: int = 2) -> float:
    """Return the percentage change from start_value to end_value.

    Example: 100 -> 80  =>  -20.0
    The return value is rounded to *precision* decimal places.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when calculating percentage change.")
    pct = (end_value - start_value) / start_value * 100.0
    return round(pct, precision)


# ---------------------------------------------------------------------------
# Additional (decoy) helpers that are *not* needed to solve the target task --
# ---------------------------------------------------------------------------

def get_dividend_yield(symbol: str, date: str) -> float:
    """Return the DIVIDEND_YIELD metric – this is purposefully irrelevant to the task."""
    return get_metric_value(symbol, "DIVIDEND_YIELD", date)


def get_all_metrics_for_symbol_on_date(symbol: str, date: str) -> Dict[str, float]:
    """Return a dictionary {metric_type: value} for every metric recorded on a date."""
    cid = get_company_id(symbol)
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_type, value FROM return_metrics WHERE company_id = ? AND date = ?",
            (cid, date),
        )
        rows = cur.fetchall()
    return {mt: float(val) for mt, val in rows}  # could include DIVIDEND_YIELD etc.
