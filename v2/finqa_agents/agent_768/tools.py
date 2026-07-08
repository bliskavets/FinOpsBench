import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Union[float, int]:
    """Utility function to execute a SELECT that returns a single cell."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s with params %s" % (query, params))
        return row[0]


# ========================= Public Tools (to be exposed to the agent) ========================= #

def get_basic_eps(year: int) -> float:
    """
    Return the basic earnings-per-share (EPS) figure for the given fiscal year.
    Arguments:
        year: four-digit fiscal year, e.g., 2007
    Returns:
        Basic EPS as a float (dollars per share)
    """
    query = "SELECT eps_basic FROM earnings_per_share WHERE year = ?;"
    return float(_fetch_single_value(query, (year,)))


def get_weighted_avg_basic_shares(year: int) -> float:
    """
    Return the weighted-average common shares outstanding (basic) for the given fiscal year.
    Arguments:
        year: four-digit fiscal year, e.g., 2007
    Returns:
        Weighted-average shares in millions (float)
    """
    query = "SELECT shares_basic FROM earnings_per_share WHERE year = ?;"
    return float(_fetch_single_value(query, (year,)))
