"""
Tools for querying synthetic_finance.db (non-augmented version).
Every tool hides raw SQL behind a small, purposeful function so that an
agent has to compose several tool calls to reach the final answer.

Only the tools required to answer the question are exposed here; more will
be added in the augmented environment.
"""

import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"


def _open_connection():
    """Internal helper to open a read-only connection to the SQLite DB."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_years_with_operating_leases() -> List[str]:
    """Return a list of years for which operating-lease amounts are stored.

    The years are returned as strings (e.g. "2010", "2011", …).  The ordering
    of years is chronological.
    """
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year FROM lease_commitments
        WHERE lease_type = 'operating'
        ORDER BY CAST(year AS INTEGER)
        """
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_operating_lease_amount(year: str) -> int:
    """Return the operating-lease obligation amount (in dollars) for `year`."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount FROM lease_commitments
        WHERE lease_type = 'operating' AND year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No operating-lease data for year {year}")
    return int(row[0])
