import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default path that will be created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Tool helpers
# -----------------------------------------------------------------------------

def _get_connection():
    """Return a fresh sqlite3 connection to the synthetic finance DB."""
    # We keep connections short-lived and open a new one on every call to keep
    # the implementation stateless (simpler for sandboxed execution).
    return sqlite3.connect(DB_PATH)

# -----------------------------------------------------------------------------
# Exposed tools
# -----------------------------------------------------------------------------

def fetch_amount_for_metric_year(metric: str, year: int) -> Union[int, float]:
    """
    Retrieve the amount (in millions USD) reported for *metric* in the given *year*.

    Parameters
    ----------
    metric : str
        Exact name of the operating-results metric (case-insensitive match).
    year : int
        Calendar year of interest (e.g. 2014).

    Returns
    -------
    float | int
        The numeric amount (in millions) corresponding to the requested row.

    Example use-case
    ----------------
    >>> fetch_amount_for_metric_year("total net revenues", 2014)
    15197
    """
    query = (
        "SELECT amount_millions FROM operating_results "
        "WHERE LOWER(metric) = LOWER(?) AND year = ?"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (metric, year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data found for metric '{metric}' in year {year}.")
    return row[0]


def compute_percentage(part: Union[int, float], whole: Union[int, float]) -> float:
    """
    Compute the percentage share that *part* represents of *whole*.

    The function returns the percentage rounded to the nearest whole number.
    It raises a ValueError if *whole* is zero.

    Example
    -------
    >>> compute_percentage(8461, 15197)
    56.0
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage: 'whole' is 0.")
    return round((part / whole) * 100, 2)
