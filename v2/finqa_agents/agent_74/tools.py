import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path used by generator


def fetch_money_pool_amount(year: int, db_path: str = DB_PATH) -> float:
    """
    Retrieve the signed amount (in thousands of dollars) of
    receivables from or (payables to) the money pool for the requested year.

    Positive value  -> receivable (asset)
    Negative value  -> payable   (liability)
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM money_pool_receivables WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No money-pool data available for year {year}.")
        return float(row[0])


def list_available_money_pool_years(db_path: str = DB_PATH) -> List[int]:
    """
    Return the list of years for which money-pool receivable / payable data exists.
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM money_pool_receivables ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]


def compute_percent_change(old_value: float, new_value: float) -> float:
    """
    Calculate the percentage change between two numeric values.

    Formula: ((new - old) / |old|) * 100
    If old_value is zero, an infinite increase is returned.
    """
    if old_value == 0:
        # Follow finance convention – undefined / infinite growth.
        return float('inf')
    return (new_value - old_value) / abs(old_value) * 100
