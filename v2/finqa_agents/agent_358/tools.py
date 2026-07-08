import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path used by the synthetic_db_generator

def _get_connection(db_path: Optional[str] = None):
    """Return a sqlite3 connection to the synthetic finance DB.
    The helper keeps connections short-lived so that every tool call is
    side-effect free.
    """
    return sqlite3.connect(db_path or DB_PATH)


def get_asset_allocation_percent(year: int, asset_class: str, db_path: str = DB_PATH) -> float:
    """
    Retrieve the percent allocation for a given asset_class in a specific year
    from the qualified defined-benefit pension plan data.

    Parameters
    ----------
    year : int
        Reporting year (e.g. 2018).
    asset_class : str
        Asset class exactly as stored in the database (e.g. "debt securities").
    db_path : str, optional
        Path to the sqlite database; defaults to the standard synthetic file.

    Returns
    -------
    float
        The percentage (in whole-percent terms, e.g. 49.0).
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT percent
            FROM pension_asset_allocations
            WHERE year = ? AND asset_class = ?
            """,
            (year, asset_class.lower()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for year={year}, asset_class='{asset_class}'.")
        return float(row[0])
    finally:
        conn.close()


def calculate_percent_change(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage change between new_value and old_value.

    The formula is: (new_value - old_value) / old_value * 100

    Raises
    ------
    ZeroDivisionError
        If old_value equals zero.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute change from a base value of zero.")
    return (new_value - old_value) / old_value * 100.0