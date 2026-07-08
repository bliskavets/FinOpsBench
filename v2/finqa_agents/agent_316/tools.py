import os
import sqlite3
from typing import List, Dict

# By default we expect the SQLite DB to be created in the working directory with
# this exact file name.  The path can be overridden at runtime by setting the
# environment variable ``SYNTHETIC_DB_PATH``.
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Helper (internal) – obtain a *read-only* connection to the database.        #
###############################################################################

def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # URI mode allows us to open in read-only just to be extra safe.
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Public tools                                                                 #
###############################################################################

def list_compensation_categories(year: int) -> List[str]:
    """
    Return a list of all stock-based compensation categories that exist for the
    given *year*.

    Example:  ["stock_options", "rsus", "espp"]
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT DISTINCT category
              FROM stock_compensation
             WHERE year = ?
            ORDER BY category
            """,
            (year,),
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


def get_compensation_amount(year: int, category: str) -> float:
    """
    Return the dollar *amount* (as stored in the DB) of the specified stock-based
    compensation *category* for the provided *year*.

    If the (year, category) pair does not exist, a ``ValueError`` is raised.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT amount
              FROM stock_compensation
             WHERE year = ? AND category = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for year={year}, category='{category}'")
        return float(row[0])


###############################################################################
# Additional (non-essential) tool – provided mostly as distraction.            #
###############################################################################

def list_available_years() -> List[int]:
    """Return a sorted list of all years for which the database has data."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT DISTINCT year FROM stock_compensation ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]
