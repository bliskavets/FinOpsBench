import sqlite3
import os
from typing import List, Dict

"""
This module exposes high-level helper functions ("tools") that an agent can
invoke while it reasons about the scenario.  The tools deliberately abstract
away the raw SQL and provide *just enough* functionality to let the agent
obtain the data it needs – but only via multiple calls / reasoning hops.

Database file location
----------------------
By default the tools expect the SQLite database to be located at the path
``synthetic_finance.db`` in the current working directory.  If you need to use
another location, set the environment variable ``SYNTHETIC_DB_PATH`` before
importing this module.
"""

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (not exported as a tool)
# ---------------------------------------------------------------------------

def _query(sql: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only SQL query against the database and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions – these are what the agent will be able to call
# ---------------------------------------------------------------------------

def list_available_indices() -> List[str]:
    """Return a list containing the names of all indices/stocks in the database."""
    rows = _query("SELECT DISTINCT index_name FROM cumulative_returns ORDER BY index_name;")
    return [r[0] for r in rows]


def list_years_for_index(index_name: str) -> List[int]:
    """Return a sorted list of years for which we have data for the given index."""
    rows = _query(
        "SELECT year FROM cumulative_returns WHERE index_name = ? ORDER BY year;",
        (index_name,)
    )
    return [int(r[0]) for r in rows]


def get_cumulative_return(index_name: str, year: int) -> float:
    """Return the cumulative total return value for the given index and year.

    The return value is the dollar value that a hypothetical $100 investment at
    the base date (Dec 31, 2010) would have grown to by the *end* of the given
    year.
    """
    rows = _query(
        "SELECT cumulative_total_return FROM cumulative_returns WHERE index_name = ? AND year = ?;",
        (index_name, year),
    )
    if not rows:
        raise ValueError(f"No data found for index '{index_name}' in year {year}.")
    return float(rows[0][0])
