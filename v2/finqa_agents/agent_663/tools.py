import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################################################
# Helper (internal) – not exposed as a tool to the agent
############################################################

def _query_single_value(query: str, params: tuple):
    """Internal helper that executes a SELECT returning a single value."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    con.close()
    if row is None:
        raise ValueError("No data returned for query {} with params {}".format(query, params))
    return row[0]

############################################################
# Exposed Tools
############################################################

def get_stock_compensation_amount(category: str, year: int) -> int:
    """
    Return the stock-based compensation amount (in millions of USD) for the
    requested category and calendar year.

    Parameters
    ----------
    category : str
        The compensation category, e.g. "rsus", "performance plans", etc.
    year : int
        The calendar year (e.g. 2007, 2008, 2009).

    Returns
    -------
    int
        The amount in millions of USD for that (category, year) pair.
    """
    query = """
        SELECT amount_million
        FROM stock_compensation
        WHERE LOWER(category)=LOWER(?) AND year=?
    """
    return int(_query_single_value(query, (category, year)))


def list_available_years_for_category(category: str) -> List[int]:
    """
    List all calendar years for which data exists in the database for a given
    compensation category. Useful for exploration when the exact years are
    unknown.

    Parameters
    ----------
    category : str
        The compensation category (case-insensitive).

    Returns
    -------
    List[int]
        Sorted list of years that have an entry for the given category.
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM stock_compensation
        WHERE LOWER(category)=LOWER(?)
        ORDER BY year
        """,
        (category,),
    )
    years = [row[0] for row in cur.fetchall()]
    con.close()
    return years


def get_total_stock_compensation_for_year(year: int) -> int:
    """
    Return the total stock-based compensation expense (in millions) summed across
    all categories for a given calendar year. This is NOT required to answer
    the target question but is available for completeness.
    """
    query = """
        SELECT SUM(amount_million)
        FROM stock_compensation
        WHERE year=?
    """
    return int(_query_single_value(query, (year,)))
