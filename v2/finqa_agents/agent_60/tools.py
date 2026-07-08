import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def get_ars_fair_value(year: int, db_path: Optional[str] = None) -> float:
    """Return the year-end fair value (in millions USD) for the company’s auction-rate securities
    classified as Level 3 significant unobservable inputs for the specified year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2008, 2009) for which the fair value should be retrieved.
    db_path : str, optional
        Path to the SQLite database. Defaults to the standard synthetic database file.

    Returns
    -------
    float
        Fair value in millions of USD.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT fair_value FROM ars_fair_values WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No fair-value data found for year {year} in database {path}.")
        return float(row[0])
    finally:
        conn.close()


def calculate_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from old_value to new_value.

    The result is expressed as a signed percentage (positive meaning increase,
    negative meaning decrease).
    """
    if old_value == 0:
        raise ValueError("Cannot compute percent change from a base value of zero.")
    return (new_value - old_value) / old_value * 100
