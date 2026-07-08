import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

#############################
#  Low-level DB utilities   #
#############################

def _get_connection():
    """Return a connection to the SQLite DB. A helper that hides the DB path."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"The database file '{DB_PATH}' does not exist. Make sure the synthetic DB was generated first."
        )
    return sqlite3.connect(DB_PATH)

########################################
#  Public tools exposed to the agent   #
########################################

def get_company_value_by_year(company_name: str, year: int) -> Optional[float]:
    """Return the index value for a given company and year.

    Parameters
    ----------
    company_name : str
        The exact company name as stored in the database.
    year : int
        Calendar year of interest.

    Returns
    -------
    Optional[float]
        The index value if the record exists, otherwise None.
    """
    query = (
        "SELECT index_value FROM company_performance "
        "WHERE company_name = ? AND year = ?"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name, year))
        row = cur.fetchone()
    return row[0] if row else None


def calculate_percentage_growth(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Calculate percentage growth from old_value to new_value.

    The result is rounded to `decimals` decimal places and formatted with a percent sign.
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when calculating growth.")
    growth = (new_value - old_value) / old_value * 100
    growth_rounded = round(growth, decimals)
    format_str = "{:." + str(decimals) + "f}%"
    return format_str.format(growth_rounded)
