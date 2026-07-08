import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ------------------------------
# Low-level internal helper
# ------------------------------

def _fetch_single_numeric(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a SELECT returning a single numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        # Row tuple -> first column
        return row[0]
    finally:
        conn.close()

# ------------------------------
# Public tool functions
# ------------------------------

def get_data_center_change_2014_2013() -> Optional[float]:
    """
    Return the percentage-point change for the cost category "data center cost"
    between fiscal years 2014 and 2013.
    """
    query = (
        "SELECT change_2014_2013 FROM subscription_cost_changes "
        "WHERE lower(cost_category) = 'data center cost'"
    )
    return _fetch_single_numeric(query, ())


def get_data_center_change_2013_2012() -> Optional[float]:
    """
    Return the percentage-point change for the cost category "data center cost"
    between fiscal years 2013 and 2012.
    """
    query = (
        "SELECT change_2013_2012 FROM subscription_cost_changes "
        "WHERE lower(cost_category) = 'data center cost'"
    )
    return _fetch_single_numeric(query, ())


def compute_difference(first_value: float, second_value: float) -> float:
    """
    Compute the arithmetic difference `first_value - second_value`.
    This helper exists so that an agent must retrieve both individual numbers
    first and only then calculate the desired result in a second hop.
    """
    return first_value - second_value