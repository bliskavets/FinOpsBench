import sqlite3
from typing import List, Optional

"""
Toolbox for querying the synthetic finance database.
All functions are thin wrappers around the underlying SQLite database and expose
only the minimal operations needed by an agent to retrieve goodwill balances.
The database file is expected to be located at ``synthetic_finance.db`` in the
current working directory (the same location where the DB-generator scripts
store it by default).
"""

DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Internal helper that runs a query expected to return a single numeric
    value. If no row is found, returns ``None``.
    """
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.execute(query, params)
        row = cur.fetchone()
        return row[0] if row is not None else None
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Publicly exposed tools                                                      
# ---------------------------------------------------------------------------

def list_segments_with_goodwill(date: str) -> List[str]:
    """Return a list of segment names that have a recorded goodwill balance on
    the given calendar date.

    Arguments
    ---------
    date : str
        Date string in ISO-8601 format (YYYY-MM-DD), e.g. ``"2014-12-31"``.
    """
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.execute(
            """
            SELECT segment
            FROM goodwill_balances
            WHERE balance_date = ?
            ORDER BY segment
            """,
            (date,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        con.close()


def get_goodwill_balance(segment: str, date: str) -> Optional[float]:
    """Return the goodwill balance (in millions of USD) for the specified
    *segment* on *date*.

    If the segment has no recorded balance on that date, the function returns
    ``None``.
    """
    return _fetch_one(
        """
        SELECT balance_millions
        FROM goodwill_balances
        WHERE segment = ? AND balance_date = ?
        """,
        (segment, date),
    )
