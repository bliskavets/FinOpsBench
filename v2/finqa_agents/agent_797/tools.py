import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"

############################
# Low-level helpers (private)
############################

def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    """Internal helper that executes a SELECT and fetches a single row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row

############################
# Public tools             #
############################

def list_liquid_asset_items(year: int) -> List[Tuple[str, float]]:
    """
   Return a list of (asset_type, value_in_billions) tuples for all liquid asset
    records recorded for a given fiscal year.
    The caller can later sum the individual components if needed.
    """
    query = """
        SELECT asset_type, value_billion
        FROM liquid_assets
        WHERE year = ?
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, (year,))
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

def get_senior_and_subordinated_debt(year: int, as_of_date: str = "2017-12-31") -> float:
    """
   Fetch the senior and subordinated debt figure (in billions) for a given fiscal
    year and report date (formatted as YYYY-MM-DD).
    """
    row = _fetch_one(
        """
        SELECT value_billion FROM senior_subordinated_debt
        WHERE year = ? AND report_date = ?
        """,
        (year, as_of_date),
    )
    if row is None:
        raise ValueError("Debt figure not found for the specified year/date")
    return row[0]

# A tiny convenience tool to help compute percentages. It is *not* strictly
# necessary but nudges agents toward multi-hop solutions.

def compute_percentage(numerator: float, denominator: float, precision: int = 0) -> str:
    """
   Compute (numerator / denominator)*100 and return it as a string with a % sign.
    Precision controls rounding; default is 0 (nearest whole percent).
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a percentage")
    percent = (numerator / denominator) * 100
    fmt = f"{{:.{precision}f}}%" if precision > 0 else "{:.0f}%"
    return fmt.format(percent)
