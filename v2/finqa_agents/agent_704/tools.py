import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

############################
# Helper internal function #
############################

def _get_connection():
    """Return a new SQLite connection to the finance DB."""
    return sqlite3.connect(DB_PATH)

############################
# Public-facing tools       #
############################

def fetch_option_count(officer_name: str, year: int) -> Optional[int]:
    """Return the number of stock-option shares granted to the specified executive for the given year.

    Arguments:
        officer_name: Full name of the executive exactly as recorded in the filings.
        year: Calendar year of the grant (e.g. 2008).

    Returns:
        Integer number of options, or None if no grant exists.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT option_count
            FROM stock_option_grants
            WHERE lower(officer_name) = lower(?) AND grant_year = ?
            """,
            (officer_name, year),
        )
        row = cur.fetchone()
        return row[0] if row else None

def fetch_exercise_price_for_year(year: int) -> Optional[float]:
    """Return the option exercise price (USD) used for grants made in the specified year.

    Arguments:
        year: Calendar year of the grant (e.g. 2008).

    Returns:
        The exercise price per option as a float, or None if the year is not found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT exercise_price
            FROM stock_option_grants
            WHERE grant_year = ?
            LIMIT 1
            """,
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row else None

def multiply(a: float, b: float) -> float:
    """Utility tool that multiplies two numbers and returns the product."""
    return a * b

def convert_to_millions(amount: float, round_to: int = 1) -> float:
    """Convert a dollar amount to millions and round to the specified decimal precision.

    Arguments:
        amount: Amount in absolute USD.
        round_to: Number of decimal places to round to (default 1).

    Returns:
        Amount expressed in millions, rounded accordingly.
    """
    millions = amount / 1_000_000
    return round(millions, round_to)
