"""
Tools for the *augmented* synthetic environment.
------------------------------------------------
These helpers expose safe, purpose-specific functionality on top of the
`synthetic_finance.db` created by `synthetic_db_generator_augmented.py`.

Design goals
~~~~~~~~~~~~
1.  Never expose raw SQL to the agent – only constrained, documented
    functions.
2.  Make the information necessary to answer the question reachable but
    force at least **three hops** (identifier lookup  ➜  raw figure in
    *thousands*  ➜  unit conversion  ➜  arithmetic).
3.  Provide a handful of *decoy* helpers that look plausible yet are
    irrelevant, increasing the reasoning challenge for an agent.

All monetary amounts stored in the DB are in **thousands** of USD.  When
an amount is returned in *millions* the name/description of the tool
will make that clear.
"""
from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import Union

DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level (private) helpers
###############################################################################

def _connect():
    """Return a fresh connection to the sqlite database."""
    return sqlite3.connect(DB_PATH)


@lru_cache(maxsize=32)
def _get_year_id(year: int) -> int:
    """Translate a fiscal *year* (e.g., 2013) into the internal surrogate
    key used by the DB schema."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM years WHERE fiscal_year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in the database.")
        return int(row[0])


@lru_cache(maxsize=64)
def _get_metric_id(metric_name: str) -> int:
    """Return the surrogate *metric_id* for a given *metric_name*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in the database.")
        return int(row[0])


@lru_cache(maxsize=128)
def _fetch_yearly_amount_thousand(year_id: int, metric_id: int) -> float:
    """Return the *amount* stored in *yearly_financials* for the given
    (year_id, metric_id).  The figure is in **thousands** of USD."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousand
            FROM yearly_financials
            WHERE year_id = ? AND metric_id = ?;
            """,
            (year_id, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No yearly amount found for year_id={year_id}, metric_id={metric_id}"
            )
        return float(row[0])

###############################################################################
# Public tools exposed to the agent – *only* these are imported elsewhere
###############################################################################

def get_year_key(year: int) -> int:
    """Return the internal DB key for the supplied fiscal *year* (e.g., 2013).

    Example
    -------
    >>> get_year_key(2013)
    4   # (value depends on seed order)"""
    return _get_year_id(year)


def get_metric_key(metric_name: str) -> int:
    """Return the internal DB key for the supplied *metric_name*.

    Common metric names include:
      - 'cash_provided_by_operating_activities'
      - 'free_cash_flow'
    """
    return _get_metric_id(metric_name)


def get_yearly_metric_amount_thousand(year: int, metric_name: str) -> float:
    """Fetch a *yearly* metric figure expressed in **thousands** of USD.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2013)
    metric_name : str
        Name of the metric (exact DB spelling)

    Returns
    -------
    float
        Amount in *thousands* of USD.
    """
    year_id = _get_year_id(year)
    metric_id = _get_metric_id(metric_name)
    return _fetch_yearly_amount_thousand(year_id, metric_id)


def convert_thousand_to_million(amount_thousand: Union[int, float]) -> float:
    """Convert a monetary value from thousands to millions (divide by 1000)."""
    return amount_thousand / 1000.0


def calculate_difference(minuend: float, subtrahend: float) -> float:
    """Return `minuend - subtrahend`.  Simple arithmetic helper so agents can
    keep financial logic inside tool calls and concentrate on reasoning."""
    return minuend - subtrahend


def format_percentage(numerator: float, denominator: float, precision: int = 1) -> str:
    """Compute `(numerator / denominator) * 100` and return as a formatted string
    with a trailing percent sign.

    Example
    -------
    >>> format_percentage(856.9, 1548.2)
    '55.3%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero when calculating a percentage")
    pct = numerator / denominator * 100.0
    return f"{pct:.{precision}f}%"

###############################################################################
# Decoy / distraction helpers (not needed for the official solution)
###############################################################################

def sum_quarterly_metric_amount_thousand(year: int, metric_name: str) -> float:
    """Return the *sum* of quarterly amounts for a metric in a given year.
    NOTE: quarterly numbers include random noise and therefore **will not**
    reconcile exactly to the annual disclosure.  Using this helper may mislead
    an agent that does not understand the underlying data generation."""
    year_id = _get_year_id(year)
    metric_id = _get_metric_id(metric_name)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(amount_thousand), 0)
            FROM quarterly_financials
            WHERE year_id = ? AND metric_id = ?;
            """,
            (year_id, metric_id),
        )
        total = cur.fetchone()[0]
        return float(total)


def get_exchange_rate_to_usd(currency_code: str) -> float:
    """Return the synthetic exchange rate (USD per `currency_code`).  Completely
    irrelevant to the free-cash-flow task but provided as plausible noise."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT usd_per_unit FROM exchange_rates WHERE currency_code = ?;",
            (currency_code.upper(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Currency '{currency_code}' not found in exchange_rates table")
        return float(row[0])
