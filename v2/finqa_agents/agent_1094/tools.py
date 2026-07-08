import os
import sqlite3
from typing import List, Tuple, Optional

# Default path where the synthetic database generator stores the DB.
DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _open_conn(db_path: str = DEFAULT_DB_PATH):
    """Open a read-only connection to the sqlite DB (helper)."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{db_path}'. Make sure to run the generator first."
        )
    # Using URI with immutable flag to prevent accidental writes
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
#                               TOOL FUNCTIONS
# -----------------------------------------------------------------------------

def get_available_report_years() -> List[int]:
    """Return a list of report years for which regulated-businesses summary data is available."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT report_year FROM regulated_businesses_summary ORDER BY report_year")
        return [row[0] for row in cur.fetchall()]


def get_total_customers(year: int) -> int:
    """Return the total number of customers for American Water regulated businesses in the given year.

    Example usage:
        >>> get_total_customers(2014)
        3219192
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_customers FROM regulated_businesses_summary WHERE report_year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No customer data available for year {year}.")
        return row[0]


def get_estimated_population_served_millions(year: int) -> float:
    """Return the estimated population served (in millions) for regulated businesses in the specified year.

    Example:
        >>> get_estimated_population_served_millions(2014)
        11.9
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT estimated_population_millions FROM regulated_businesses_summary WHERE report_year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No population data available for year {year}.")
        return row[0]
