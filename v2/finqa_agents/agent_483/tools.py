import os
import sqlite3
from typing import Optional

# Default path where the synthetic database is expected to live.
DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None):
    """Return a SQLite connection to the synthetic finance database."""
    path = db_path or DEFAULT_DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{path}'. Did you run the generator?"
        )
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
#                             FINANCE DATA TOOLS
# ---------------------------------------------------------------------------

def get_increase_impact(year: int, db_path: Optional[str] = None) -> float:
    """Return the impact (in millions of USD) on fair market value that results
    from a 10 % INCREASE in interest rates for the specified calendar year.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT increase_impact FROM interest_rate_impact WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for year {year} in interest_rate_impact table.")
    return float(row[0])


def get_decrease_impact(year: int, db_path: Optional[str] = None) -> float:
    """Return the impact (in millions of USD) on fair market value that results
    from a 10 % DECREASE in interest rates for the specified calendar year.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT decrease_impact FROM interest_rate_impact WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for year {year} in interest_rate_impact table.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float, precision: int = 1) -> float:
    """Return the ratio numerator / denominator rounded to the given number of
    decimal places (default = 1). If the denominator is zero, raises ZeroDivisionError.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for ratio computation is zero.")
    ratio = numerator / denominator
    return round(ratio, precision)
