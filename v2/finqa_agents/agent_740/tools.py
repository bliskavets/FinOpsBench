import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ------------------------------
# Internal helpers (not exposed as tools)
# ------------------------------

def _query_single_value(sql: str, params: tuple) -> Optional[float]:
    """Run a SQL query expected to return a single numeric cell and return it as float."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])

# ------------------------------
# Exposed tools
# ------------------------------

def get_operating_income_by_segment(segment: str, year: int) -> float:
    """
    Return the operating income (in thousands of dollars) for the supplied business
    `segment` and `year`.
    Example: get_operating_income_by_segment("asia-pacific", 2016) -> 68338.0
    """
    sql = (
        "SELECT operating_income_thousands FROM operating_income_by_segment "
        "WHERE segment = ? AND year = ?"
    )
    result = _query_single_value(sql, (segment.lower(), year))
    if result is None:
        raise ValueError(f"No operating income found for segment '{segment}' in {year}.")
    return result


def get_total_operating_income(year: int) -> float:
    """
    Return the total company operating income (in thousands of dollars) for a given `year`.
    Example: get_total_operating_income(2016) -> 417471.0
    """
    sql = (
        "SELECT operating_income_thousands FROM operating_income_by_segment "
        "WHERE segment = 'total' AND year = ?"
    )
    result = _query_single_value(sql, (year,))
    if result is None:
        raise ValueError(f"Total operating income not found for year {year}.")
    return result


def calculate_percentage(part: float, whole: float, as_string: bool = True):
    """
    Calculate what percentage `part` is of `whole`.
    By default returns a rounded integer percentage followed by the '%' sign (e.g. '16%').
    When `as_string` is False, returns the raw float percentage.
    """
    if whole == 0:
        raise ZeroDivisionError("The 'whole' value provided is zero, cannot compute percentage.")
    pct = part / whole * 100.0
    return f"{round(pct)}%" if as_string else pct
