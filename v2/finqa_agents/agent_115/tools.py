import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # expected location created by synthetic_db_generator.py


def _get_connection():
    """Create a read-only connection to the synthetic finance database."""
    # URI with immutable=1 makes the connection read-only in newer SQLite versions.
    # Fall back to normal connection if URI fails.
    try:
        return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(DB_PATH)


# ===================== TOOLS AVAILABLE TO THE AGENT ===================== #

def get_modification_charge_for_year(year: int) -> float:
    """
   Retrieve the recognised charge (in millions of US dollars) stemming from
    modifications of vesting and exercise terms of stock-option awards for
    the specified calendar year.

    Parameters
    ----------
    year : int
        The fiscal year for which the charge amount is requested.

    Returns
    -------
    float
        The amount of the recognised charge for that year, expressed in
        millions of dollars.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
            FROM   charges_modifications
            WHERE  year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data available for year {year}.")
        return float(row[0])


def list_years_with_modification_charges() -> List[int]:
    """
   Return a list of fiscal years for which the database contains recognised
    charges related to modifications of stock-option vesting/exercise terms.
    (This tool is *not* strictly necessary for the task but may help an
    agent discover applicable years.)
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM charges_modifications ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]


def compute_ratio(numerator: float, denominator: float) -> float:
    """
   Compute and return the ratio of two numeric values, rounded to two decimal
    places.

    This is handy for quickly determining proportional relationships between
    two amounts obtained from other tools.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator provided to compute_ratio is zero.")
    return round(numerator / denominator, 2)
