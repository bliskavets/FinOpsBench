import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default location where the generator stores the DB


def _fetchall(query: str, params: tuple = ()):
    """Utility helper that runs a read-only query and returns all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def get_quarter_names_for_year(year: int) -> List[str]:
    """
   Return all quarter labels that exist for the requested calendar year.

    Example return value::
        ["quarter ended march 31", "quarter ended june 30", ...]
    """
    rows = _fetchall(
        "SELECT quarter FROM stock_prices WHERE year = ? ORDER BY quarter", (year,)
    )
    return [r[0] for r in rows]


def get_high_price_for_year_and_quarter(year: int, quarter_name: str) -> float:
    """
   Look up the *high* stock price for a specific (year, quarter) pair.
    The *quarter_name* must match the exact label stored in the DB.

    Raises
    ------
    ValueError
        If no matching record exists.
    """
    rows = _fetchall(
        "SELECT high_price FROM stock_prices WHERE year = ? AND quarter = ?",
        (year, quarter_name),
    )
    if not rows:
        raise ValueError(f"No price found for {year} – '{quarter_name}'.")
    return float(rows[0][0])


def compute_growth_rate(initial_price: float, final_price: float) -> float:
    """
   Given two prices, compute the percentage growth from *initial_price* to
    *final_price*.

    Formula::
        ((final - initial) / initial) * 100
    """
    if initial_price == 0:
        raise ValueError("initial_price cannot be zero when computing growth rate")
    return (final_price - initial_price) / initial_price * 100


__all__ = [
    "get_quarter_names_for_year",
    "get_high_price_for_year_and_quarter",
    "compute_growth_rate",
]