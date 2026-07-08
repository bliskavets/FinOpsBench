import sqlite3
from functools import lru_cache

_DB_PATH = "synthetic_finance.db"  # default location used by generator

@lru_cache(maxsize=None)
def _get_conn():
    """Internal helper that opens a cached connection to the sqlite DB."""
    return sqlite3.connect(_DB_PATH)

# -------------------------------------------------------------
# TOOL 1
# -------------------------------------------------------------

def get_gross_margin_percentage(year: int) -> float:
    """Return the gross-margin percentage for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which the gross-margin percentage is requested.

    Returns
    -------
    float
        The gross-margin percentage value, e.g. 43.9 for the year 2012.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT gross_margin_percentage FROM financial_metrics WHERE year = ?",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No gross-margin data found for year {year}")
    return float(row[0])

# -------------------------------------------------------------
# TOOL 2
# -------------------------------------------------------------

def compute_difference(later_year_percentage: float, earlier_year_percentage: float) -> float:
    """Compute the increase (or decrease) between two percentages.

    This helper abstracts the arithmetic step so that an agent must use two
    separate tools: one (or more) to obtain raw values and another to combine
    them.

    Parameters
    ----------
    later_year_percentage : float
        Percentage corresponding to the more recent year (e.g. 2012).
    earlier_year_percentage : float
        Percentage corresponding to the earlier year (e.g. 2011).

    Returns
    -------
    float
        The arithmetic difference rounded to one decimal place.
    """
    diff = later_year_percentage - earlier_year_percentage
    # keep one digit after the decimal point as in the expected answer
    return round(diff, 1)
