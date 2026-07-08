import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location for the synthetic database

# -----------------------------------------------------------------------------
# Tool 1: Fetch year-end balance
# -----------------------------------------------------------------------------

def get_year_end_balance(year: int, db_path: Optional[str] = None) -> float:
    """Return the balance of redeemable non-controlling interest at December 31st of the
    given year.

    Parameters
    ----------
    year : int
        Calendar year for which the balance is requested (e.g. 2010, 2011).
    db_path : str, optional
        Path to the SQLite database.  If omitted, the default synthetic database
        path is used.

    Returns
    -------
    float
        Balance in millions of USD for the specified year.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_at_december31
              FROM redeemable_non_controlling_interest
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No balance stored for year {year} in database {path}.")
        return float(row[0])
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Tool 2: Calculate percentage change
# -----------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from `old_value` to `new_value`.

    The result is expressed as a positive/negative percentage (e.g. 3.2 means
    +3.2%).  It is *not* formatted with a percent sign so that agents can
    perform additional processing if desired.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change relative to zero.")
    return (new_value - old_value) / old_value * 100.0