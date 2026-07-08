"""tools_augmented.py – Extended abstraction layer over the augmented synthetic
finance database.

All functions declared here are *tools* that may be invoked by a Tool-Calling
agent.  No direct SQL access is exposed; instead we offer semantically meaningful
helpers that force the agent to piece together several hops to reach the final
answer (rate of return for Global Payments between 2002-05-31 and 2003-05-31).

The design purposefully includes utility functions that are *not* strictly
necessary so that an unwary agent could take detours.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not tools – therefore no docstring that the agent sees)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Public tool functions – *exported* for the agent
# ---------------------------------------------------------------------------

def list_all_company_names() -> List[str]:
    """Return an alphabetically sorted list with the names of all companies in the database."""
    cur = _get_connection().cursor()
    cur.execute("SELECT name FROM companies ORDER BY name ASC")
    return [row["name"] for row in cur.fetchall()]


def get_company_ticker(company_name: str) -> str:
    """Return the stock-ticker symbol that corresponds to *company_name*.

    Example
    -------
    >>> get_company_ticker("Global Payments Inc.")
    'GPN'
    """
    cur = _get_connection().cursor()
    cur.execute("SELECT ticker FROM companies WHERE name = ?", (company_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown company name: {company_name!r}")
    return row["ticker"]


def get_company_sector(ticker: str) -> str:
    """Return the GICS-like sector for the given *ticker*.  (Distractor tool.)"""
    cur = _get_connection().cursor()
    cur.execute("SELECT sector FROM companies WHERE ticker = ?", (ticker,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Ticker {ticker!r} not found in companies table.")
    return row["sector"]


def get_fiscal_year_end_date(year: int) -> str:
    """Return ISO-8601 string for May-31 of the supplied *year*."""
    return datetime(year, 5, 31).strftime("%Y-%m-%d")


def get_total_return_series_id(ticker_or_index_symbol: str) -> int:
    """Return the *series_meta.id* for the total-return time-series of the given entity.

    Works for both equity tickers (companies) and index symbols.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT id FROM series_meta
        WHERE metric = 'total_return' AND (
              (entity_type = 'company' AND entity_id = (SELECT id FROM companies WHERE ticker = ?))
           OR (entity_type = 'index'   AND entity_id = (SELECT id FROM indexes  WHERE symbol = ?))
        )
        """,
        (ticker_or_index_symbol, ticker_or_index_symbol),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No total-return series found for symbol {ticker_or_index_symbol!r}")
    return int(row["id"])


def get_series_value_on(series_id: int, date: str) -> float:
    """Fetch the indexed value for *series_id* on the specified *date* (YYYY-MM-DD)."""
    cur = _get_connection().cursor()
    cur.execute(
        """SELECT value FROM performance_values WHERE series_id = ? AND as_of = ?""",
        (series_id, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No observation for series_id={series_id} on {date}. Check date or series id."
        )
    return float(row["value"])


def compute_percentage_return(start_value: float, end_value: float) -> str:
    """Compute (end − start) / start expressed as a percentage with one decimal place."""
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute return")
    pct = (end_value - start_value) / start_value * 100
    return f"{pct:.1f}%"


def get_latest_total_return_value(ticker: str) -> float:
    """Return the *latest* available total-return index level for *ticker* (distractor)."""
    series_id = get_total_return_series_id(ticker)
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT value FROM performance_values WHERE series_id = ? ORDER BY as_of DESC LIMIT 1",
        (series_id,),
    )
    return float(cur.fetchone()["value"])
