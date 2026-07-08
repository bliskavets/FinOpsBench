import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # default path used by the DB generator

# -----------------------------  LOW-LEVEL HELPERS  -----------------------------

def _get_connection(db_path: str = None):
    """Return a sqlite3 connection to the finance database (read-only)."""
    path = db_path or _DB_PATH
    # `check_same_thread=False` allows tools to be called from different threads
    return sqlite3.connect(path, check_same_thread=False)

# -----------------------------  PUBLIC TOOLS  ---------------------------------

def get_risk_free_rate(year: int, db_path: str = None) -> float:
    """
   Return the risk-free interest rate (in percent, as a float) for the given
    calendar year.

    Example:
        >>> get_risk_free_rate(2005)
        4.19
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT rate FROM RiskFreeRates WHERE year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No risk-free rate found for year {year} in database")
    return float(row[0])


def list_years_with_risk_free_rate(db_path: str = None) -> List[int]:
    """Return a sorted list of years for which a risk-free rate is stored."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year FROM RiskFreeRates ORDER BY year ASC")
    rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """
   Compute the percentage change from *old_value* to *new_value*.

    Formula: ((new - old) / old) * 100
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero for percentage change")
    return (new_value - old_value) / old_value * 100.0

# -----------------------------  END OF FILE  ----------------------------------