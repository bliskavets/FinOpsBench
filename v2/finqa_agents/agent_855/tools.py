import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location for the synthetic DB


def _fetch_single_value(query: str, params: Tuple) -> float:
    """Utility helper to execute a query that returns a single REAL value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return float(row[0])
    finally:
        conn.close()


def retrieve_index_value(index_name: str, year: int) -> float:
    """
    Retrieve the cumulative value of an investment in a given index on a
    particular year-end date (31-Dec-<year>).  The values are stored in the
    database as the dollar amount that $100 would have grown to by that date.

    Parameters
    ----------
    index_name : str
        Name of the index (e.g., "S&P 500").  The lookup is case-insensitive.
    year : int
        Four-digit year (e.g., 2015).

    Returns
    -------
    float
        The cumulative dollar value for that index on 31-Dec of the requested
        year.
    """
    query = (
        "SELECT cumulative_value FROM index_cumulative_values "
        "WHERE LOWER(index_name) = LOWER(?) AND year = ?;"
    )
    return _fetch_single_value(query, (index_name, year))


def compute_return_percentage(initial_value: float, final_value: float) -> float:
    """
    Compute the percentage return given an initial and final dollar value.

    The formula used is:
        percentage = (final_value - initial_value) / initial_value * 100

    Parameters
    ----------
    initial_value : float
        The starting value of the investment.
    final_value : float
        The ending value of the investment.

    Returns
    -------
    float
        Percentage return (e.g., 80.67 for an 80.67% gain).
    """
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when computing return.")
    return (final_value - initial_value) / initial_value * 100


def list_available_indices() -> List[str]:
    """Return a list of all distinct index names stored in the database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT index_name FROM index_cumulative_values ORDER BY index_name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()