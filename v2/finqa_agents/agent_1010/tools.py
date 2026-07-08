import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # All tools assume the DB is created beforehand under this filename

###############################
# Low-level DB access helper  #
###############################

def _query_single_value(query: str, params: tuple):
    """Utility to fetch a single value from the SQLite DB and return it as a python object."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows for parameters %s" % (params,))
        return row[0]
    finally:
        conn.close()

#############################################
# Public tools exposed to the language model#
#############################################

def list_available_expense_years() -> List[int]:
    """
    Return a list of years for which rental expense data is stored.
    Useful as a discovery step before fetching concrete numbers.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute("SELECT year FROM rental_expenses ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_rental_expense(year: int) -> float:
    """
    Given a fiscal year, return the rental expense for operating leases for that year (in millions of USD).
    Example usage: get_rental_expense(2009) -> 57.2
    """
    return float(_query_single_value(
        "SELECT amount_million FROM rental_expenses WHERE year = ?;",
        (int(year),),
    ))


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """
    Calculate the percentage change going from old_value to new_value.
    The formula used is: ((new - old) / old) * 100
    Example: calculate_percentage_change(49.0, 57.2) -> 16.734693...
    """
    if old_value == 0:
        raise ValueError("Old value cannot be zero when calculating percentage change.")
    return (new_value - old_value) / old_value * 100.0
