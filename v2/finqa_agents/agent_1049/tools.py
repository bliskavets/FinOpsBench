import sqlite3
from typing import List, Tuple, Dict
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper – internal use only
# -----------------------------------------------------------------------------

def _open_conn():
    """Open a read-only connection to the SQLite DB shipped with the package."""
    # The URI trick ensures the database is opened read-only so that agents
    # cannot modify it even if they try.
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# -----------------------------------------------------------------------------
# Public tools – these will be exposed to the agent
# -----------------------------------------------------------------------------

def list_available_series() -> List[str]:
    """Return a list of all common-stock series that have total-return records.

    Example return value: ["DISCA", "DISCB", "DISCK"].
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT symbol FROM shareholder_returns")
        rows = cur.fetchall()
    return sorted(r[0] for r in rows)


def get_symbol_for_series_letter(letter: str) -> str:
    """Map a series letter (A, B, C – case insensitive) to its ticker symbol.

    Returns the upper-case ticker, e.g. "A" -> "DISCA".
    Raises a ValueError if the mapping is unknown.
    """
    letter = letter.strip().upper()
    mapping = {"A": "DISCA", "B": "DISCB", "C": "DISCK"}
    if letter not in mapping:
        raise ValueError(f"Unknown series letter '{letter}'.")
    return mapping[letter]


def get_total_return_values(symbol: str) -> List[Tuple[str, float]]:
    """Return all (date, value) pairs for the given ticker symbol ordered by date."""
    symbol = symbol.strip().upper()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT date, value
            FROM shareholder_returns
            WHERE symbol = ?
            ORDER BY date
            """,
            (symbol,),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"No data found for symbol '{symbol}'.")
    return [(d, float(v)) for d, v in rows]


def get_return_value_on(symbol: str, date: str) -> float:
    """Return the cumulative total shareholder return value for the symbol on the specific date.

    Example: get_return_value_on("DISCB", "2017-12-31") -> 78.01
    """
    symbol = symbol.strip().upper()
    date = date.strip()
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM shareholder_returns WHERE symbol = ? AND date = ?",
            (symbol, date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value not found for symbol '{symbol}' on date '{date}'.")
    return float(row[0])


def calculate_percentage_change(start_value: float, end_value: float, precision: int = 2) -> float:
    """Utility tool that returns percentage change from start_value to end_value.

    A positive number denotes growth, a negative number denotes decline.
    The result is rounded to the requested precision (default = 2 decimal places).
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when calculating percentage change.")
    pct = (end_value - start_value) / start_value * 100.0
    return round(pct, precision)
