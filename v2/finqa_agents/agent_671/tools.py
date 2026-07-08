import sqlite3
from typing import List, Tuple, Optional
import os

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

##############################
# Tools available to the LLM #
##############################

def list_years_with_share_grants(start_year: int, end_year: int) -> List[int]:
    """Return a sorted list of fiscal years for which the database
    contains information about common-stock share grants between
    ``start_year`` and ``end_year`` (both inclusive).

    The tool intentionally provides only the list of available years –
    the agent will need to use another tool to fetch the actual number
    of shares for each year.  This forces the agent to perform the task
    in multiple hops.
    """
    _assert_db_exists()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """SELECT year FROM share_grants
               WHERE year BETWEEN ? AND ?
               ORDER BY year;""",
        (start_year, end_year),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def fetch_share_grants(year: int) -> Optional[int]:
    """Return the number of common-stock shares granted in the specified
    ``year``.  If the year is not present in the database, ``None`` is
    returned.
    """
    _assert_db_exists()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT shares FROM share_grants WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


#########################
# Internal util helpers #
#########################

def _assert_db_exists():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"The database file '{DB_PATH}' does not exist. "
            "Run synthetic_db_generator.py first to create it."
        )
