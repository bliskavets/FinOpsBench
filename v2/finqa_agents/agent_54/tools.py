import sqlite3
from typing import Optional

"""
A collection of helper utilities that simulate the only interface an agent has to
retrieve data from the synthetic financial database.  These utilities expose
very narrow, human-readable functions so that the agent cannot run arbitrary SQL
but can still obtain the numeric facts required to reason about the task.

The database is created by ``synthetic_db_generator.py`` and defaults to the
file name ``synthetic_finance.db`` in the current working directory.  All tools
open a *read-only* connection for safety and close it immediately after the
needed value is fetched.

Only a subset of functions are provided below; they are sufficient (but not
necessarily the only possible route) to compute the percentage change in
inventory balances caused by reporting under the LIFO method instead of FIFO.
"""

_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Low-level internal helper (NOT exposed as a tool, therefore no docstring)
# ---------------------------------------------------------------------------

def _fetch_single_number(query: str, params: tuple) -> Optional[int]:
    """Internal helper that executes *query* and returns the first column."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions (these are what the agent can call)
# ---------------------------------------------------------------------------

def get_fifo_inventory(year: int) -> int:
    """Return the net inventory balance reported under the FIFO method for *year*.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2005).

    Returns
    -------
    int
        Inventory balance in USD (in thousands) valued under FIFO for the given
        year.
    """
    value = _fetch_single_number(
        "SELECT fifo_net FROM inventory_balances WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No FIFO inventory balance found for year {year}")
    return value


def get_lifo_inventory(year: int) -> int:
    """Return the net inventory balance reported under the LIFO method for *year*.

    Parameters
    ----------
    year : int
        The fiscal year of interest.

    Returns
    -------
    int
        Inventory balance in USD (in thousands) valued under LIFO for the given
        year.
    """
    value = _fetch_single_number(
        "SELECT lifo_net FROM inventory_balances WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No LIFO inventory balance found for year {year}")
    return value


def list_available_years() -> list[int]:
    """Return a list of all fiscal years for which inventory data exists."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cursor = conn.execute("SELECT year FROM inventory_balances ORDER BY year")
        years = [int(row[0]) for row in cursor.fetchall()]
        return years
    finally:
        conn.close()