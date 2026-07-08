"""tools.py
---------------------------------------------------------------------
High-level helper functions ("tools") that allow an agentic model to
retrieve information from the synthetic finance database **without**
exposing raw SQL.  Each tool is a small, single-purpose function with a
concise, human-readable name and docstring so that an LLM can decide
when and how to use it.
---------------------------------------------------------------------
The database is created by `synthetic_db_generator.py` and stored in the
file `synthetic_finance.db` that sits in the same folder as this module.
All helper functions open a *read-only* connection, run a very small SQL
query internally and then close the connection again so that users of
these tools do not have to think about database details.
---------------------------------------------------------------------
"""

import os
import sqlite3
from typing import List

_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------

def _query_db(query: str, params: tuple):
    """Run a read-only SQL query and return all rows."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file not found at '{_DB_PATH}'. Make sure you have "
            "executed synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = lambda cursor, row: row[0]  # return first column only
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ------------------------------------------------------------------
# Public tools (exposed to the agent)
# ------------------------------------------------------------------

def get_all_obligation_types() -> List[str]:
    """
    Return a list with the names of all obligation types present in the
    commitments table (e.g., "lease obligations", "purchase obligations").
    """
    return _query_db("SELECT DISTINCT obligation_type FROM commitments", ())


def get_years_for_obligation_type(obligation_type: str) -> List[int]:
    """
    Given an obligation type, return the list of all years for which we
    have recorded commitment amounts.
    Example: get_years_for_obligation_type("lease obligations") ➜ [2015, …]
    """
    return _query_db(
        "SELECT year FROM commitments WHERE obligation_type = ? ORDER BY year",
        (obligation_type,),
    )


def get_amount_millions(obligation_type: str, year: int) -> int:
    """
    Return the commitment amount *in millions of USD* for the given
    obligation type and year.
    Example: get_amount_millions("lease obligations", 2015) ➜ 142
    """
    rows = _query_db(
        "SELECT amount_millions FROM commitments WHERE obligation_type = ? AND year = ?",
        (obligation_type, year),
    )
    if not rows:
        raise ValueError(
            f"No data found for obligation_type='{obligation_type}', year={year}."
        )
    return rows[0]
