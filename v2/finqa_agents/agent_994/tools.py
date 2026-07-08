import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_connection():
    """Internal helper that returns a cached read-only connection to the SQLite DB."""
    # The URI mode=ro opens the DB read-only so tools can only read, not alter, the data
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def get_index_value(company: str, year: int) -> float:
    """
    Retrieve the indexed performance value (base $100) for a given company and year.

    Parameters
    ----------
    company : str
        Name of the company or market index (case-insensitive match).
    year : int
        Calendar year we want the index value for (e.g. 2017).

    Returns
    -------
    float
        The stored index value.  If no record is found, raises a ValueError.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT index_value FROM stock_performance
        WHERE LOWER(company) = LOWER(?) AND year = ?
        """,
        (company, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No index value found for {company} in {year}.")
    return row[0]


def calculate_roi(initial_value: float, final_value: float) -> float:
    """
    Calculate the Return on Investment (ROI) percentage given an initial and final value.

    The formula used is: (final_value - initial_value) / initial_value * 100.

    Parameters
    ----------
    initial_value : float
        The value at the starting point of the investment.
    final_value : float
        The value at the selling point of the investment.

    Returns
    -------
    float
        ROI expressed as a percentage (e.g. 268.0 for 268%).
    """
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when calculating ROI.")
    return (final_value - initial_value) / initial_value * 100