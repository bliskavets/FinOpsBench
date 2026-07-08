import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################
# Database-access utilities
############################

def _fetch_one(query: str, params: tuple = ()):
    """Internal helper to execute a SELECT that should return a single row/column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % query)
    return row[0]

############################
# Public tools
############################

def list_available_rent_years() -> List[int]:
    """
    Return a sorted list of fiscal years for which the database contains
    rent expense information.
    Example: [2006, 2007, 2008]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM rent_expense ORDER BY year ASC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_annual_rent_expense(year: int) -> float:
    """
    Retrieve the rent expense for a particular fiscal year.
    The returned value is expressed in millions of dollars.
    If the requested year does not exist, an error is raised.
    """
    amount = _fetch_one("SELECT amount_million FROM rent_expense WHERE year = ?;", (year,))
    return float(amount)


def get_future_minimum_lease_total() -> float:
    """
    Return the total future minimum lease payments amount.
    The value is stored in millions of dollars (converted during DB generation).
    """
    amount = _fetch_one("SELECT amount_million FROM future_minimum_lease WHERE description LIKE '%total future minimum lease payments%';")
    return float(amount)
