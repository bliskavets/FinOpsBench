import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

# -----------------------------
# Helper: internal connection
# -----------------------------

def _query_single_value(sql: str, params: tuple) -> Optional[int]:
    """Run a query that should return exactly one row with one column (integer).
    Returns None if no row found."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

# -----------------------------
# Public tools available to the agent
# -----------------------------

def get_route_miles(year: int) -> int:
    """Return the number of *route miles* for the specified year.
    A *route mile* represents the length of the railroad network without
    double-counting parallel tracks.
    Example: get_route_miles(2013) -> 31838"""
    sql = "SELECT miles FROM track_miles WHERE year = ? AND category = 'route'"
    result = _query_single_value(sql, (year,))
    if result is None:
        raise ValueError(f"No data for route miles in {year}")
    return result


def get_total_track_miles(year: int) -> int:
    """Return the *total track miles* (all categories combined) for the given year.
    Example: get_total_track_miles(2013) -> 50861"""
    sql = "SELECT miles FROM track_miles WHERE year = ? AND category = 'total miles'"
    result = _query_single_value(sql, (year,))
    if result is None:
        raise ValueError(f"No data for total miles in {year}")
    return result


def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Compute the percentage of *part* over *whole*.
    Returns a string formatted with the requested number of decimal places and a % sign.
    Example: compute_percentage(31838, 50861) -> '62.6%'
    """
    if whole == 0:
        raise ValueError("Whole cannot be zero when computing percentage")
    pct = part / whole * 100
    fmt = f"{{pct:.{decimals}f}}%"
    return fmt.format(pct=pct)
