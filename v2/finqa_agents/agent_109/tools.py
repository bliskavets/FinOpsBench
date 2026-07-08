import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_suffix('.db').parent / 'synthetic_finance.db'

# ------------- Helper -----------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()):  # internal helper, not exposed as a tool
    """Internal helper that runs a SELECT returning a single value."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}. Have you executed the generator?")

    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row[0] if row else None

# ------------- Tools -------------------------------------------------------------------

def get_available_fuel_hedge_years():
    """Return a list of all years for which we have fuel-hedge data available."""
    query = "SELECT year FROM fuel_hedges ORDER BY year;"
    if not DB_PATH.exists():
        return []
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(query)
        years = [r[0] for r in cur.fetchall()]
    finally:
        conn.close()
    return years


def get_gallons_hedged(year: int):
    """Return the gallons hedged for a given year (integer)."""
    return _fetch_one("SELECT gallons_hedged FROM fuel_hedges WHERE year=?;", (year,))


def calculate_ratio(numerator: float, denominator: float):
    """Return the ratio of two numeric values rounded to two decimals (numerator / denominator)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating ratio.")
    return round(numerator / denominator, 2)
