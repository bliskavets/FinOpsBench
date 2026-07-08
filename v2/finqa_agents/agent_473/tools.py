"""tools.py

High-level helper functions ("tools") that provide **business-oriented** access to the
synthetic finance database.  The tools wrap the raw SQL queries so that an agent
(or any other caller) never needs to write SQL directly.

Only a **subset** of the tools is strictly required to work out the answer to
our target question, but additional helpers can be added later when the
environment is augmented.
"""

import sqlite3
from typing import List, Dict, Any

# All tools assume the database lives in the working directory under this name.
_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Utility helpers (not exposed as tools)                                     |
# ---------------------------------------------------------------------------

def _connect():
    """Return a new sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(_DB_PATH)


def _fetch_one(query: str, params: tuple):
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: tuple) -> List[sqlite3.Row]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools                                                               |
# ---------------------------------------------------------------------------

def get_shares_added_by_event_keyword(keyword: str) -> int:
    """Return the *total* number of shares added to outstanding capital for all
    share events whose **description** contains the given keyword
    (case-insensitive).  If no event matches the keyword, the function returns 0.

    Example use-cases:
    - "Technoguide"  -> 1347485
    - "Secondary"    -> some other number depending on filler data
    """
    query = (
        """
        SELECT COALESCE(SUM(shares_outstanding_delta), 0)
        FROM   share_events
        WHERE  LOWER(description) LIKE '%' || LOWER(?) || '%'
        """
    )
    return int(_fetch_one(query, (keyword,)))


def get_year_end_outstanding_shares(year: int) -> int:
    """Return the officially reported number of shares outstanding at **year-end**
    for the given calendar year.

    Example:
        get_year_end_outstanding_shares(2002) -> 582173115
    """
    query = "SELECT outstanding_shares FROM year_end_outstanding WHERE year = ?"
    result = _fetch_one(query, (year,))
    if result is None:
        raise ValueError(f"No year-end record found for year {year}.")
    return int(result)


def list_share_event_descriptions(year: int = None) -> List[Dict[str, Any]]:
    """Return meta-data (id, date, description, shares_outstanding_delta) for
    *all* share events, optionally filtered by **year**.

    While not required to answer the target question directly, this utility can
    help an agent explore the space of available events.
    """
    if year is None:
        query = "SELECT id, event_date, description, shares_outstanding_delta FROM share_events ORDER BY event_date"
        params = ()
    else:
        query = (
            "SELECT id, event_date, description, shares_outstanding_delta "
            "FROM   share_events "
            "WHERE  strftime('%Y', event_date) = ? "
            "ORDER  BY event_date"
        )
        params = (str(year),)

    rows = _fetch_all(query, params)
    return [dict(r) for r in rows]


# A registry that the agent implementation can automatically inspect.
__all__ = [
    "get_shares_added_by_event_keyword",
    "get_year_end_outstanding_shares",
    "list_share_event_descriptions",
]
