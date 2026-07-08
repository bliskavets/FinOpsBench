import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple):
    """Internal helper to run a SELECT that returns a single row/column."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in database")
        return row[0]


# ---------------------- Public tools exposed to the agent ---------------------- #

def get_total_conduit_assets(year: int) -> float:
    """Return the total conduit assets (in billions USD) for the specified year."""
    query = "SELECT amount FROM conduit_assets WHERE country = 'total' AND year = ?"
    return _fetch_single_value(query, (year,))


def get_available_years() -> list:
    """List all distinct years for which conduit asset data exists."""
    query = "SELECT DISTINCT year FROM conduit_assets ORDER BY year"
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
    return [r[0] for r in rows]


def calculate_percentage_change(new_value: float, old_value: float) -> str:
    """Calculate percentage change from old_value to new_value and format as a string with one decimal place and a % sign."""
    new_d, old_d = Decimal(str(new_value)), Decimal(str(old_value))
    pct = (new_d - old_d) / old_d * Decimal(100)
    pct = pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{pct}%"