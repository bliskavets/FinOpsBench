"""tools_augmented.py – Extended toolset built on the augmented synthetic_finance.db

The goal of this module is to expose *abstract* helper functions that an
agent can chain together to retrieve the data required to compute the total
value of Leo P. Denault’s 2008 stock-option grant.  At the same time we add a
handful of supplementary / distracting tools that are **not** necessary for
the optimal reasoning path but look plausibly useful.

All tools are thin wrappers around the underlying SQLite database created by
synthetic_db_generator_augmented.py.  Direct SQL access is intentionally *not*
exposed – every interaction must go through one of the functions below.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _get_conn():
    """Return a NEW sqlite3 connection object pointing at the finance DB."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Core tools required for the correct solution
# ---------------------------------------------------------------------------

def get_executive_id(full_name: str) -> Optional[int]:
    """Return the internal numeric id for the given executive, or None.

    Arguments:
        full_name: The executive's full legal name as recorded (case-insensitive).
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM executives WHERE lower(name) = lower(?)",
            (full_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_option_grant_row(executive_id: int, year: int) -> Optional[Tuple[int, int]]:
    """Fetch the (option_count, price_id) pair for a grant.

    Returns None if no grant exists for that id/year.  If multiple grants exist
    for an executive in the same year, the *largest* option_count row is
    returned (this helps in case extra noisy rows exist with incorrect price)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT option_count, price_id
            FROM option_grants
            WHERE executive_id = ? AND grant_year = ?
            ORDER BY option_count DESC
            LIMIT 1
            """,
            (executive_id, year),
        )
        return cur.fetchone()  # Either (count, price_id) or None


def get_price_by_id(price_id: int) -> Optional[float]:
    """Return the exercise price (USD) corresponding to the given price_id."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT price FROM option_prices WHERE id = ?", (price_id,))
        row = cur.fetchone()
        return float(row[0]) if row else None


def multiply(a: float, b: float) -> float:
    """Pure mathematical helper – multiply two numbers and return the product."""
    return a * b


def convert_to_millions(amount: float, decimals: int = 1) -> float:
    """Convert a dollar amount to millions, rounding to *decimals* decimal places."""
    return round(amount / 1_000_000, decimals)

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def get_executive_division(full_name: str) -> Optional[str]:
    """Return the business division an executive belongs to (metadata only)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT division FROM executives WHERE lower(name) = lower(?)",
            (full_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def list_executives_in_division(division: str) -> List[str]:
    """Return a list of executive names working in the specified division."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM executives WHERE lower(division) = lower(?)",
            (division,),
        )
        return [r[0] for r in cur.fetchall()]


def average_option_count_for_year(year: int) -> Optional[float]:
    """Compute the *average* number of options granted across all executives for a year."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT AVG(option_count) FROM option_grants WHERE grant_year = ?",
            (year,),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else None


def max_exercise_price_year() -> Tuple[int, float]:
    """Return the year with the single highest recorded exercise price and the price itself."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year, price FROM option_prices ORDER BY price DESC LIMIT 1"
        )
        return cur.fetchone()
