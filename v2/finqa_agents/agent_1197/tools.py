import os
import sqlite3
from typing import Tuple

DB_PATH = os.environ.get("FIN_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Internal helper to open a read-only connection to the synthetic finance DB."""
    # SQLite URI trick to open read-only. Falls back to normal if not supported.
    readonly_uri = f"file:{DB_PATH}?mode=ro"
    try:
        return sqlite3.connect(readonly_uri, uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(DB_PATH)


# ------------------- PUBLIC TOOLS ------------------- #

def get_tax_examination_years(jurisdiction: str) -> Tuple[int, int]:
    """
    Retrieve the first and last open tax years for a given U.S. state jurisdiction.

    Parameters
    ----------
    jurisdiction : str
        Name of the U.S. state (case-insensitive), for example: "mississippi".

    Returns
    -------
    (start_year, end_year) : Tuple[int, int]
        A tuple containing the earliest open tax year and the latest open tax year
        (inclusive) during which the company's tax filings can still be examined
        by that state.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT first_open_year, last_open_year
               FROM tax_examinations
              WHERE lower(jurisdiction) = lower(?)""",
        (jurisdiction,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No tax examination record found for jurisdiction '{jurisdiction}'.")

    return int(row[0]), int(row[1])


def calculate_year_span(start_year: int, end_year: int) -> int:
    """
    Given a start year and an end year (inclusive), compute how many calendar
    years of tax examination are open. For example, for 2009–2012 the span is 3
    because the audits can cover 2009, 2010, and 2011 (the difference between
    the years).

    The formula used is: span = end_year - start_year
    This mimics the specific definition used in the original financial note.
    """
    if end_year < start_year:
        raise ValueError("end_year must be greater than or equal to start_year")
    return end_year - start_year
