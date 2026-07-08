import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

DB_PATH = Path("synthetic_finance.db")

############################################################
# Helper – internal DB connection context manager
############################################################

def _connect():
    """Return a new connection to the synthetic finance database.
    The helper is **not** exposed as a tool – it is only used by the
    tool-level functions below.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found. Have you run synthetic_db_generator.py?"
        )
    return sqlite3.connect(DB_PATH)

############################################################
# Public tool functions (these are the ones the agent can call)
############################################################

def list_quarter_periods_for_year(year: int) -> List[str]:
    """Return a list with the textual descriptions of all quarterly periods
    (e.g. "quarter ended june 30") that are available in the database for the
    supplied *year*.
    """
    with _connect() as conn:
        rows = conn.execute(
            """SELECT period FROM quarterly_prices WHERE year = ? ORDER BY id""",
            (year,),
        ).fetchall()
    return [r[0] for r in rows]

def get_high_price(year: int, period: str) -> float:
    """Return the *high* share price for the given *year* and *period*.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2004).
    period : str
        The textual label of the quarter (must match the value returned by
        list_quarter_periods_for_year).
    """
    with _connect() as conn:
        row = conn.execute(
            """SELECT high FROM quarterly_prices WHERE year = ? AND LOWER(period) = LOWER(?)""",
            (year, period),
        ).fetchone()
    if row is None:
        raise ValueError(f"No high price data found for {year}, '{period}'.")
    return row[0]

def get_low_price(year: int, period: str) -> float:
    """Return the *low* share price for the specified *year* and *period*.
    Arguments mirror those of get_high_price.
    """
    with _connect() as conn:
        row = conn.execute(
            """SELECT low FROM quarterly_prices WHERE year = ? AND LOWER(period) = LOWER(?)""",
            (year, period),
        ).fetchone()
    if row is None:
        raise ValueError(f"No low price data found for {year}, '{period}'.")
    return row[0]

def compute_percentage_change(from_value: float, to_value: float, decimal_places: int = 1) -> float:
    """Compute the percentage change from *from_value* to *to_value*.

    The result is positive if *to_value* > *from_value* and negative otherwise.
    By default the answer is rounded to one decimal place because financial
    disclosures usually present percentage changes to a single-decimal accuracy.
    """
    if from_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero base value.")
    pct = (to_value - from_value) / from_value * 100
    return round(pct, decimal_places)
