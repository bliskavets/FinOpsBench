import sqlite3
from pathlib import Path

_DB_PATH = Path("synthetic_finance.db")

# Low-level helper (kept private – *not* exposed as a tool)
# Opens a read-only connection to the SQLite database and fetches a single value.

def _fetch_single_value(query: str, params: tuple):
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {_DB_PATH.resolve()} – run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    result = cur.fetchone()
    conn.close()
    if result is None:
        raise ValueError("No data returned from database for the given parameters.")
    return result[0]


def get_reinsurance_receivables_for_year(year: int) -> int:
    """Retrieve the amount (in thousands of USD) of reinsurance and premium receivables for a given year."""
    query = "SELECT reinsurance_premium_receivables FROM receivable_metrics WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return the ratio of two numeric values rounded to two decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    return round(numerator / denominator, 2)
