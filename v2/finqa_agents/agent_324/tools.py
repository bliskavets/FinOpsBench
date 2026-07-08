import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################################################
# Helper (internal)                                        #
############################################################

def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper that executes the given query and returns the first
    column of the first row or ``None`` if no row is found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

############################################################
# Public tools exposed to the agent                        #
############################################################

def get_outstanding_shares(as_of_date: str) -> int:
    """
    Return the number of outstanding shares for the specified date.

    Parameters
    ----------
    as_of_date : str
        Date in ISO format (YYYY-MM-DD).

    Returns
    -------
    int
        Number of outstanding shares that were reported on *as_of_date*.
        If the date is not found an exception is raised.
    """
    shares = _fetch_single_value(
        "SELECT outstanding_shares FROM company_stats WHERE stat_date = ?;",
        (as_of_date,),
    )
    if shares is None:
        raise ValueError(f"No outstanding share data for date {as_of_date}")
    return shares


def get_registered_holders(as_of_date: str) -> int:
    """
    Return the number of registered holders for the specified date.

    Parameters
    ----------
    as_of_date : str
        Date in ISO format (YYYY-MM-DD).

    Returns
    -------
    int
        Number of registered holders that were reported on *as_of_date*.
        If the date is not found an exception is raised.
    """
    holders = _fetch_single_value(
        "SELECT registered_holders FROM company_stats WHERE stat_date = ?;",
        (as_of_date,),
    )
    if holders is None:
        raise ValueError(f"No registered holder data for date {as_of_date}")
    return holders

# The list of callables that the agent sees as tools
__all__ = [
    "get_outstanding_shares",
    "get_registered_holders",
]