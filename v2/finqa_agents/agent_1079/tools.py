import sqlite3
from typing import Optional
import os

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

############################
# Tool 1
############################

def get_average_total_advances(year: int, db_path: Optional[str] = None) -> float:
    """Return the average *total* short-duration advances (in millions of USD) for the requested year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2013, 2014)
    db_path : str, optional
        Custom path to the SQLite database; defaults to the standard synthetic file.

    Returns
    -------
    float
        Average total short-duration advances expressed in millions of USD.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT avg_total_advances_mil
            FROM short_duration_advances
            WHERE year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No data found for year {year} in the database.")
        return float(row[0])
    finally:
        conn.close()

############################
# Tool 2
############################

def compute_percentage_change(new_value: float, old_value: float) -> str:
    """Compute percentage change from old_value to new_value and format as a string with one decimal place.

    Returns for instance "3.1%".
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; percentage change is undefined.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct, 1)}%"