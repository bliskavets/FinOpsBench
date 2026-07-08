import sqlite3
from datetime import date
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_conn(db_path: Optional[str] = None):
    """Return a *new* sqlite3 connection to the synthetic database.

    A fresh connection each call avoids potential concurrency / state issues that
    could arise when an external agent calls multiple tools back-to-back.
    """
    return sqlite3.connect(db_path or _DB_PATH)


# ---------------------------------------------------------------------------
#   Quarter-level helpers (split in two hops on purpose)
# ---------------------------------------------------------------------------

def find_quarter_id(fiscal_year: int, quarter_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal database id for the requested quarter.

    Parameters
    ----------
    fiscal_year : int
        Four-digit year (e.g. 2004).
    quarter_name : str
        One of the textual identifiers stored in the DB, e.g. "Q4".
    db_path : str, optional
        Path to SQLite database. Defaults to `synthetic_finance.db`.
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT id FROM quarterly_prices
               WHERE fiscal_year = ? AND fiscal_quarter = ?""",
            (fiscal_year, quarter_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Quarter not found: {fiscal_year} {quarter_name}")
        return row[0]


def get_low_price_by_quarter_id(quarter_id: int, db_path: Optional[str] = None) -> float:
    """Given a quarter's row id, return its recorded low price."""
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT low_price FROM quarterly_prices WHERE id = ?",
            (quarter_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Quarter id not found: {quarter_id}")
        return float(row[0])


# ---------------------------------------------------------------------------
#   Daily price helper
# ---------------------------------------------------------------------------

def get_closing_price(trade_date: str, db_path: Optional[str] = None) -> float:
    """Return the closing price for a specific ISO date (YYYY-MM-DD)."""
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT close_price FROM daily_closing_prices WHERE trade_date = ?",
            (trade_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No closing price for date {trade_date}")
        return float(row[0])


# ---------------------------------------------------------------------------
#   Simple financial math utility
# ---------------------------------------------------------------------------

def calculate_percentage_change(start_price: float, end_price: float) -> float:
    """Return percentage change from start_price to end_price rounded to one decimal."""
    if start_price == 0:
        raise ZeroDivisionError("start_price cannot be zero when computing percentage change")
    return round((end_price - start_price) / start_price * 100, 1)
