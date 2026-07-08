import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple):
    """Internal helper to run a SELECT that should return a single row/column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No record found for the provided parameters.")
    return row[0]


def get_available_categories(year: int) -> List[str]:
    """
   Return a list of all reserve change categories that exist for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2008).

    Returns
    -------
    List[str]
        A list of category names such as ["beginning_of_year", "extensions_discoveries_additions", ...].
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT category FROM bitumen_reserves WHERE year = ? ORDER BY category", (year,)
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_reserve_amount_by_category(year: int, category: str) -> float:
    """
   Return the amount (in millions of barrels) for a given reserve change category in a given year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2008)
    category : str
        The reserve change category, e.g., "extensions_discoveries_additions".

    Returns
    -------
    float
        The amount in millions of barrels (can be negative for revisions/production).
    """
    amount = _fetch_one(
        "SELECT amount_million_barrels FROM bitumen_reserves WHERE year = ? AND category = ?",
        (year, category),
    )
    return float(amount)


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
   Compute a percentage value and return it formatted as a string with the specified number of decimals
    followed by a percent sign.

    Example: compute_percentage(6, 388) -> "1.5%"
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation cannot be zero.")
    percentage = (numerator / denominator) * 100
    fmt_str = "{:." + str(decimals) + "f}%"
    return fmt_str.format(round(percentage, decimals))
