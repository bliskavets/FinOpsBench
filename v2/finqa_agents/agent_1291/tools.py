import os
import sqlite3
from typing import List

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###########################################################################
# Helper (internal) – not exposed as a tool to the agent
###########################################################################

def _open_connection():
    """Open a read-only connection to the SQLite database."""
    # URI mode allows opening the database in read-only mode so that the agent
    # cannot tamper with the data even if it tries to.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###########################################################################
# TOOLS
###########################################################################

def get_years_for_company(company: str) -> List[int]:
    """
    Return the list of calendar years for which performance information is
    available for a given company or index.

    Parameters
    ----------
    company : str
        Company / index name *exactly* as stored in the database (case-insensitive).

    Returns
    -------
    List[int]
        A sorted list of years (e.g. [2013, 2014, 2015, 2016, 2017, 2018]).
    """
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year
        FROM performance
        WHERE LOWER(company)=LOWER(?)
        ORDER BY year
        """,
        (company,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_cumulative_total_value(company: str, year: int) -> float:
    """
    Fetch the cumulative total-return value (dollar value, base 100 = $100) for
    the specified company and calendar year.

    Example
    -------
    >>> get_cumulative_total_value("jpmorgan chase", 2018)
    189.57
    """
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_value
        FROM performance
        WHERE LOWER(company)=LOWER(?) AND year=?
        """,
        (company, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No entry found for {company} in {year}.")
    return row[0]
