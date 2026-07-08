"""
Tools for querying the synthetic finance database (step 3).
Only a small, task-focused subset of tools is exposed so that an agent
must compose several calls to arrive at the final answer.
"""

import sqlite3
from typing import List

# Path to the SQLite DB created by `synthetic_db_generator.py`
_DB_PATH = "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a fresh SQLite connection (read-only)."""
    # SQLite doesn’t enforce read-only easily; we just open and close quickly.
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Primary tools an agent will need to chain together
# ---------------------------------------------------------------------------

def get_unrecognized_tax_balance(year: int) -> int:
    """
    Retrieve the balance of unrecognized tax benefits (absolute value, in
    millions of USD) at 31-Dec of the specified *year*.
    Example usage:
        >>> get_unrecognized_tax_balance(2008)
        435
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT balance_millions FROM unrecognized_tax_benefits WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No balance information found for year {year}.")
        return int(row[0])
    finally:
        conn.close()


def calculate_absolute_difference(amount1: int, amount2: int) -> int:
    """
    Calculate the absolute numeric difference between *amount1* and *amount2*.
    The helper is intentionally separated from DB access so that an agent must
    perform multiple steps (fetch → fetch → calculate).
    """
    return abs(amount1 - amount2)


# ---------------------------------------------------------------------------
# Auxiliary / distractor tool (not required but available)
# ---------------------------------------------------------------------------

def list_tracked_years() -> List[int]:
    """
    Return the list of years for which unrecognized-tax-benefit balances are
    stored in the database.  This can help an agent discover valid inputs but
    is *not* strictly necessary to answer the target question.
    """
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT year FROM unrecognized_tax_benefits ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()