import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

def _get_connection(db_path: str = DB_PATH):
    """Internal helper to obtain a read-only connection to the synthetic DB."""
    # `uri=True` allows us to open the file in read-only mode which prevents accidental writes
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Tools that will be exposed to the agent
# ---------------------------------------------------------------------------

def fetch_valuation_allowance_balance(year: int) -> int:
    """
    Return the valuation-allowance balance (in USD thousands) recorded at
    December 31 of the specified year.

    Parameters
    ----------
    year : int
        Calendar year for which the December-31 balance is requested.

    Returns
    -------
    int
        Balance at December 31 of the given year (e.g. 21579 for 2011).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance
            FROM valuation_allowance
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No valuation-allowance data for year {year}.")
        return int(row[0])


def compute_percentage_change(start_value: int, end_value: int) -> float:
    """
    Compute the percentage change from *start_value* to *end_value*.

    The result is negative when *end_value* < *start_value*.

    Examples
    --------
    >>> compute_percentage_change(100, 90)
    -10.0
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute percentage change.")
    return (end_value - start_value) / start_value * 100.0
