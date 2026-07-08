"""tools.py – Step 3
=====================
A *minimal but multi-hop* tool layer that exposes information about stock-option
awards through **business-level** helpers instead of raw SQL.  These are the
only capabilities an eventual agent will see at this step.

The question to solve
---------------------
    How many total stock options were granted in 2014 and 2015 combined?

To make the reasoning path at least two hops we purposefully split the journey
into separate tools:
    1. list_available_grant_years()  – discover which fiscal years exist.
    2. get_options_granted_for_year(year) – retrieve the grant amount per year.
    3. add_numbers(a, b) – helper arithmetic (forces an extra tool call or the
       agent’s own computation).

All tools operate on the SQLite database created by *synthetic_db_generator.py*.
"""

from __future__ import annotations

import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location used by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a context-managed SQLite connection to the synthetic database."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = lambda cur, row: row[0]  # return scalars when possible
    return conn

# ---------------------------------------------------------------------------
# Tool 1 – discover years
# ---------------------------------------------------------------------------

def list_available_grant_years() -> List[int]:
    """Return a sorted list of fiscal years for which option-grant data exist."""
    with _get_connection() as conn:
        years = conn.execute("SELECT year FROM stock_option_grants ORDER BY year ASC;").fetchall()
    return years

# ---------------------------------------------------------------------------
# Tool 2 – amount for a given year
# ---------------------------------------------------------------------------

def get_options_granted_for_year(year: int) -> int:
    """Return the number of stock-option awards granted in *year*.

    Raises
    ------
    KeyError – if *year* is not present in the database.
    """
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT options_granted FROM stock_option_grants WHERE year = ?;", (year,)
        ).fetchone()
    if row is None:
        raise KeyError(f"No grant data found for year {year}.")
    return int(row)

# ---------------------------------------------------------------------------
# Tool 3 – simple arithmetic helper
# ---------------------------------------------------------------------------

def add_numbers(a: int, b: int) -> int:
    """Return *a + b*.

    Provided as a convenience so an LLM agent can offload arithmetic to a tool
    rather than performing it purely in-context.
    """
    return a + b
