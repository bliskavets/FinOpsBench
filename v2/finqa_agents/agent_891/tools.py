import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_one(query: str, params: tuple):
    """Internal helper to query a single value from the DB."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for given parameters")
        return row[0]


def list_stock_repurchase_fiscal_years() -> List[str]:
    """
    Return a list with all fiscal year labels for which the database contains
    average stock-repurchase prices. The labels may represent a single year
    (e.g., "2007") or a range (e.g., "2005-2006").
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT fiscal_year FROM stock_repurchase_average_prices ORDER BY fiscal_year")
        return [row[0] for row in cur.fetchall()]


def get_average_repurchase_price(fiscal_year: str) -> float:
    """
    Given a fiscal-year label, return the average price per share (in dollars)
    that the company paid when repurchasing its own stock during that period.
    Raises a ValueError if the supplied fiscal year is not present in the DB.
    """
    query = (
        "SELECT average_price FROM stock_repurchase_average_prices "
        "WHERE fiscal_year = ?"
    )
    return float(_fetch_one(query, (fiscal_year,)))


def calculate_percentage_change(old_price: float, new_price: float) -> float:
    """
    Compute the percentage change from old_price to new_price using the
    standard formula: (new - old) / old * 100.
    A negative result indicates a decrease.
    """
    if old_price == 0:
        raise ZeroDivisionError("old_price cannot be zero when computing percentage change")
    return (new_price - old_price) / old_price * 100.0
