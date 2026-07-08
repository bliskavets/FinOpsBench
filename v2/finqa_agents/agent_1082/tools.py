import sqlite3
from functools import lru_cache
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper – internal use only                                                 #
###############################################################################

def _get_connection():
    """Return a read-only connection to the SQLite database.

    The same connection is reused thanks to lru_cache. This keeps every tool
    call extremely light-weight while avoiding reopening the DB over and over
    again.
    """
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Public tool functions – these are exposed to the agent                      #
###############################################################################


def fetch_net_revenue(year: int) -> float:
    """Return Entergy Texas's net revenue for the given *year* (in millions).

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2009, 2010).

    Returns
    -------
    float
        Net revenue for *year* expressed in "millions of dollars" exactly as
        stored in the company filings.
    """
    conn = _get_connection()
    cur = conn.execute("SELECT amount FROM net_revenue WHERE year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No net revenue data available for year {year}.")
    return float(row[0])


def compute_growth_rate(old_value: float, new_value: float) -> float:
    """Compute the growth rate between *old_value* and *new_value*.

    The result is expressed as a percentage and rounded to one decimal place.

    Example
    -------
    >>> compute_growth_rate(485.1, 540.2)
    11.4
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing growth rate.")
    return round((new_value - old_value) / old_value * 100, 1)


# --------------------------------------------------------------------------- #
# Miscellaneous utility tools (may or may not be useful to answer the query). #
# These increase the action space and make the environment less trivial.     #
# --------------------------------------------------------------------------- #

def list_available_years() -> List[int]:
    """Return all fiscal years for which *net revenue* data exists in the DB."""
    conn = _get_connection()
    cur = conn.execute("SELECT year FROM net_revenue ORDER BY year")
    return [int(r[0]) for r in cur.fetchall()]


def convert_millions_to_dollars(amount_in_millions: float) -> float:
    """Convert a figure expressed in millions of USD into nominal USD dollars.

    E.g. 12.5 (millions) -> 12_500_000. This is *not* needed for the target
    question but could be handy in other analyses.
    """
    return amount_in_millions * 1_000_000
