import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default name created by synthetic_db_generator.py


def _get_db_connection(db_path: Optional[str] = None):
    """Internal helper that returns a read-only SQLite connection."""
    path = db_path or DB_PATH
    # Use uri mode to open read-only; if not supported in caller's sqlite build
    # fall back to normal open.
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        conn = sqlite3.connect(path)
    return conn


def get_future_min_rental_payment(year: int, db_path: Optional[str] = None) -> int:
    """
    Retrieve the future minimum rental payment (in millions of USD) for the given year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2008).
    db_path : str, optional
        Path to the SQLite database. Defaults to `synthetic_finance.db` in the
        current working directory.

    Returns
    -------
    int
        Rental payment in millions for the specified year.
    """
    conn = _get_db_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT amount_millions FROM future_min_rental_payments WHERE year = ?""",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No payment record found for year {year}.")
        return row[0]
    finally:
        conn.close()


def subtract_values(value_a: int, value_b: int) -> int:
    """
    Generic arithmetic helper that subtracts the second value from the first.

    This is intentionally provided as a separate tool so that an agent must
    combine multiple tool calls (i.e., fetch individual values first, then
    compute the decrease) rather than receiving the answer in a single hop.

    Parameters
    ----------
    value_a : int
        Minuend – the value from which `value_b` will be subtracted.
    value_b : int
        Subtrahend – the value to subtract from `value_a`.

    Returns
    -------
    int
        Difference `value_a - value_b`.
    """
    return value_a - value_b