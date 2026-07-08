import sqlite3
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# tools.py
# ---------------------------------------------------------------------------
# These are the high-level, human-readable tools that an agent can invoke to
# obtain information required to answer the question:
#   "what is the total amount amortized to revenue in the last three years, (in millions)?"
#
# The agent is **not** given raw SQL access.  Instead it must compose calls to
# these abstractions and perform its own reasoning / math.
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # All tools assume the default location

###############################################################################
# Helper (internal – not exposed as a tool)                                     
###############################################################################

def _connect() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # Use URI mode so we can open the database read-only for safety.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

###############################################################################
# EXPOSED TOOLS                                                                 
###############################################################################

def list_available_years() -> List[int]:
    """
    Return a list of years (int) for which amortized-to-revenue data exist.

    Example:
        >>> list_available_years()
        [2007, 2008, 2009]
    """
    conn = _connect()
    try:
        cur = conn.execute("SELECT year FROM amortized_revenue ORDER BY year ASC;")
        years = [row[0] for row in cur.fetchall()]
        return years
    finally:
        conn.close()


def get_amortized_revenue_amount(year: int) -> int:
    """
    Given a year, return the amount (in millions) that was amortized to revenue.

    Arguments:
        year (int): The fiscal year of interest.

    Returns:
        int: The amount in millions.  Raises ValueError if the year is unknown.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT amount_millions FROM amortized_revenue WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No amortized-revenue information for year {year}.")
        return row[0]
    finally:
        conn.close()

###############################################################################
# Utility to expose all tool callables in a dict (useful for agent wiring)      
###############################################################################

def get_toolkit() -> Dict[str, Any]:
    """Return a mapping name->callable for quick agent integration."""
    return {
        "list_available_years": list_available_years,
        "get_amortized_revenue_amount": get_amortized_revenue_amount,
    }