import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")


def _get_connection():
    """Internal helper that returns a read-only connection to the SQLite DB."""
    # Using uri mode to open the database read-only (prevents accidental writes)
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def get_instrument_value_on_date(instrument: str, date: str) -> float:
    """
    Return the recorded value for a given instrument on a specific date.

    Parameters
    ----------
    instrument : str
        Exact name of the financial instrument (e.g. "amex airline index").
    date : str
        Date in the original MM/DD/YYYY format found in the scenario (e.g. "12/31/2013").

    Returns
    -------
    float
        Numeric value (e.g. 102.0) stored in the synthetic database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM stock_performance
            WHERE instrument = ? AND date = ?
            """,
            (instrument, date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for instrument '{instrument}' on date '{date}'."
            )
        return float(row[0])


def calculate_percentage_change(start_value: float, end_value: float) -> int:
    """
    Calculate the percentage change between two numeric points and round to
    the nearest whole number.

    For example, given 102 -> 152 this will return 49.

    Parameters
    ----------
    start_value : float
        Initial value.
    end_value : float
        Final value.

    Returns
    -------
    int
        Percentage change rounded to the closest integer.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percentage change")

    change = (end_value - start_value) / start_value * 100.0
    return round(change)
