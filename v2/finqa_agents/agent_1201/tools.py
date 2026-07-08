import sqlite3
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

######################################################################
# Internal helpers (not exposed as tools)
######################################################################

@lru_cache(maxsize=None)
def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a cached sqlite3 connection object for a given path."""
    return sqlite3.connect(db_path)


def _fetch_single_value(query: str, params: tuple, db_path: str = DB_PATH) -> Optional[float]:
    """Utility to run a query that should return a single row with a single column."""
    con = _get_connection(db_path)
    cur = con.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    return None if row is None else row[0]

######################################################################
# Exposed tools
######################################################################

def get_requested_retail_rate_increase(company: str, filing_year: int, db_path: str = DB_PATH) -> Optional[float]:
    """
    Return the requested retail rate increase (in millions of dollars) for a given
    company and filing year.

    Parameters
    ----------
    company : str
        Name of the company (case insensitive match).
    filing_year : int
        Year of the rate filing.
    db_path : str, optional
        Path to the SQLite database file. Defaults to the standard synthetic DB path.

    Returns
    -------
    Optional[float]
        The requested retail rate increase expressed in millions of dollars, or
        None if no matching record is found.
    """
    query = """
        SELECT requested_retail_rate_increase_million
        FROM rate_cases
        WHERE lower(company) = lower(?) AND filing_year = ?
    """
    return _fetch_single_value(query, (company, filing_year), db_path)


def get_net_revenue_increase(company: str, filing_year: int, db_path: str = DB_PATH) -> Optional[float]:
    """
    Return the net revenue increase (in millions of dollars) associated with a
    given company's rate case for a specified filing year.

    Parameters
    ----------
    company : str
        Name of the company (case insensitive match).
    filing_year : int
        Year of the rate filing.
    db_path : str, optional
        Path to the SQLite database file. Defaults to the standard synthetic DB path.

    Returns
    -------
    Optional[float]
        The net increase in revenue expressed in millions of dollars, or None if
        no matching record is found.
    """
    query = """
        SELECT net_increase_million
        FROM rate_cases
        WHERE lower(company) = lower(?) AND filing_year = ?
    """
    return _fetch_single_value(query, (company, filing_year), db_path)
