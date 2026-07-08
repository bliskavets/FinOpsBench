import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


# ----------------------------- Helper: internal connection -----------------------------

def _get_conn(db_path: Optional[str] = None):
    """Return a read-only SQLite connection to the synthetic DB."""
    path = db_path or DB_PATH
    # URI mode ensures the DB is opened read-only to avoid accidental writes by the agent.
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# --------------------------------------------------------------------------------------
#                                    TOOL 1                                            
# --------------------------------------------------------------------------------------

def fetch_operating_expenses_for_year(year: int, db_path: Optional[str] = None) -> float:
    """Return State Street's operating-expenses amount *in billions of dollars* for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year requested (e.g., 2001).
    db_path : str, optional
        Custom path to the SQLite DB; defaults to the standard synthetic DB.

    Returns
    -------
    float
        Operating-expenses value expressed in billions of dollars.
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_billions FROM operating_expenses WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No operating-expenses data found for year {year}.")
        return float(row[0])


# --------------------------------------------------------------------------------------
#                                    TOOL 2                                            
# --------------------------------------------------------------------------------------

def fetch_growth_rate_operating_expenses(from_year: int, to_year: int, db_path: Optional[str] = None) -> float:
    """Return the percentage growth rate for operating expenses between two years.

    The value is positive for an increase, negative for a decrease.

    Parameters
    ----------
    from_year : int
        Base year of the comparison (e.g., 2000).
    to_year : int
        Year being compared against (e.g., 2001).
    db_path : str, optional
        Custom path to the SQLite DB.

    Returns
    -------
    float
        Growth rate expressed as a percentage (e.g., 8.0 for 8 %).
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT growth_percent FROM expense_growth
            WHERE metric = 'operating_expenses' AND from_year = ? AND to_year = ?;
            """,
            (from_year, to_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No growth-rate data found for operating expenses {from_year}->{to_year}."
            )
        return float(row[0])


# --------------------------------------------------------------------------------------
#                                    TOOL 3                                            
# --------------------------------------------------------------------------------------

def compute_previous_year_amount(current_amount_bil: float, growth_percent: float) -> float:
    """Given the current year's amount and the growth rate, compute the previous year's amount.

    This is a convenience arithmetic helper so that an agent (or plan) can use a
    first-class tool rather than embed arithmetic directly in its prompt.

    Parameters
    ----------
    current_amount_bil : float
        Amount for the *later* year in billions of dollars.
    growth_percent : float
        Growth percentage from the previous to the current year (e.g., 8 for an 8 % increase).

    Returns
    -------
    float
        Amount for the previous year, rounded to two decimal places (billions).
    """
    factor = 1 + (growth_percent / 100.0)
    prev = current_amount_bil / factor
    return round(prev, 2)
