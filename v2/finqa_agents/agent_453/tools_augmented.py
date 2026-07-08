"""
Tool suite for the AUGMENTED synthetic environment.

These functions provide controlled, high-level access to the underlying
SQLite database created by `synthetic_db_generator_augmented.py`.
No function allows free-form SQL; every helper is focused on a single
business concept so that an agent must orchestrate multiple calls to
solve the task.

The ground-truth path to answer the question requires **three distinct
hops**:
1. Obtain the venture id for "Chinese Acetate Ventures".
2. Fetch dividend amounts for 2010 and 2011 in *local currency* (CNY).
3. Convert each local-currency figure to USD using the corresponding
   annual FX rate.
4. Finally, compute the percentage growth helper supplied below.

Some extra utility / distraction tools are also exposed to make the
environment less trivial.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("synthetic_finance.db")  # default location used by the generators

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_conn():
    return sqlite3.connect(DB_PATH.as_posix())


def _fetch_one(query: str, params: tuple = ()):
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core domain tools required for the **true** solution
# ---------------------------------------------------------------------------

def get_venture_id_by_name(venture_name: str) -> int:
    """Return the integer primary-key id for a venture with an exact name
    match.  Raises ValueError if the venture does not exist."""
    row = _fetch_one(
        "SELECT id FROM ventures WHERE name = ?;",
        (venture_name,),
    )
    if row is None:
        raise ValueError(f"Unknown venture: {venture_name}")
    return int(row[0])


def list_dividend_years_for_venture(venture_id: int) -> List[int]:
    """Return a sorted list of fiscal years for which the venture recorded
    dividend payments (in local currency)."""
    rows = _fetch_all(
        "SELECT DISTINCT fiscal_year FROM dividend_payments WHERE venture_id = ? ORDER BY fiscal_year;",
        (venture_id,),
    )
    return [int(r[0]) for r in rows]


def get_dividend_local(venture_id: int, fiscal_year: int) -> Tuple[float, str]:
    """Return (amount_local, currency_code) for the given venture & year.
    Raises ValueError if no record exists."""
    row = _fetch_one(
        """
        SELECT amount_local, currency
        FROM dividend_payments
        WHERE venture_id = ? AND fiscal_year = ?;
        """,
        (venture_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"No dividend entry for venture_id={venture_id} and year={fiscal_year}"
        )
    amount, currency = row
    return float(amount), currency


def convert_to_usd(amount_local: float, currency: str, fiscal_year: int) -> float:
    """Convert a local-currency amount to USD using the *annual* fx rate
    stored for that year. Returns value rounded to one decimal (matching
    dividend precision in USD millions)."""
    row = _fetch_one(
        "SELECT usd_rate FROM fx_rates WHERE currency = ? AND fiscal_year = ?;",
        (currency, fiscal_year),
    )
    if row is None:
        raise ValueError(f"FX rate for {currency} in {fiscal_year} not found")
    usd_rate = float(row[0])
    return round(amount_local * usd_rate, 1)


def calculate_percentage_growth(old_value: float, new_value: float) -> float:
    """Return percentage growth from old_value to new_value rounded to one
    decimal place.

    Example: (71, 78) -> 9.9"""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero")
    growth = (new_value - old_value) / old_value * 100.0
    return round(growth, 1)

# ---------------------------------------------------------------------------
# Additional / noisy utilities (not required but potentially tempting)
# ---------------------------------------------------------------------------

def get_average_fx_rate(currency: str, start_year: int, end_year: int) -> float:
    """Return the average USD conversion rate for *currency* between the two
    inclusive fiscal years. Provided purely as distraction/useless for the
    target query, but may be helpful for other hypothetical tasks."""
    rows = _fetch_all(
        """
        SELECT usd_rate FROM fx_rates
        WHERE currency = ? AND fiscal_year BETWEEN ? AND ?;
        """,
        (currency, start_year, end_year),
    )
    if not rows:
        raise ValueError("No FX data in requested range")
    avg_rate = sum(r[0] for r in rows) / len(rows)
    return round(avg_rate, 4)


def list_ventures_by_country(country: str) -> List[str]:
    """Return names of all ventures operating in *country*."""
    rows = _fetch_all(
        "SELECT name FROM ventures WHERE country = ? ORDER BY name;",
        (country,),
    )
    return [r[0] for r in rows]
