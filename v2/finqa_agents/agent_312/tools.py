import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Tool 1: Low-level data access (abstracted)
# ---------------------------------------------------------------------------

def fetch_year_end_balance(year: int, db_path: Optional[str] = None) -> int:
    """Return the balance at December-31 for the supplied fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year to query (e.g. 2009).
    db_path : str, optional
        Location of the sqlite database; defaults to synthetic_finance.db

    Returns
    -------
    int
        Balance in thousands of dollars for the requested year.
    """
    db = db_path or DB_PATH
    conn = sqlite3.connect(db)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT balance_dec_31 FROM year_end_balances WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in database")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2: Helper for financial maths
# ---------------------------------------------------------------------------

def calculate_percentage_increase(start_value: float, end_value: float, precision: int = 4) -> float:
    """Compute percentage increase between two numeric amounts.

    The function returns a float rounded to *precision* decimal places.  It is a
    generic math helper that can be re-used to analyse other metrics.
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value cannot be zero when computing percentage increase.")
    pct = (end_value - start_value) / start_value * 100.0
    return round(pct, precision)


# ---------------------------------------------------------------------------
# Tool 3: Presentation helper
# ---------------------------------------------------------------------------

def format_percentage(value: float, decimals: int = 2) -> str:
    """Return a human readable percentage string (e.g. 10.35%)."""
    return f"{value:.{decimals}f}%"