"""tools.py

High-level helper functions ("tools") that an agent can call to retrieve
information regarding the restricted stock plan for non-management
directors.  The tools **hide** all SQL and database-handling logic so the
agent only needs to reason about which tool to call and how to combine the
results.

All tools open the SQLite database located at ``synthetic_finance.db`` by
default (the path can be overridden via the DB_PATH environment variable so
that the same code also works for the augmented database that will be
created later).
"""
from __future__ import annotations

import os
import sqlite3
from datetime import date
from typing import Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _open_db():
    """Return a connection to the SQLite database (read-only mode if possible)."""
    db_path = os.getenv("DB_PATH", "synthetic_finance.db")
    # The URI mode with mode=ro avoids accidental writes; if URI not
    # supported by the runtime build of SQLite, fall back to normal open.
    try:
        return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(db_path)


def _fetch_one(query: str, params: Tuple):
    with _open_db() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in synthetic database.")
    return row[0]

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_director_restricted_stock_shares_awarded(year: int) -> int:
    """Return the number of restricted stock *shares* awarded to
    non-management directors for a given fiscal *year*.
    Example:
        >>> get_director_restricted_stock_shares_awarded(2018)
        12228
    """
    query = (
        "SELECT shares FROM director_restricted_stock_issuances "
        "WHERE year = ?"
    )
    return _fetch_one(query, (year,))


def get_director_restricted_stock_units_awarded(year: int) -> int:
    """Return the number of restricted stock *units* awarded to
    non-management directors for a given fiscal *year*.
    Example:
        >>> get_director_restricted_stock_units_awarded(2018)
        2038
    """
    query = (
        "SELECT units FROM director_restricted_stock_issuances "
        "WHERE year = ?"
    )
    return _fetch_one(query, (year,))


def get_remaining_shares_available(statement_date: date | str) -> int:
    """Return the number of shares still available for issuance under the
    restricted stock plan for non-management directors *as of* a given date.

    The *statement_date* can be either a ``datetime.date`` instance or an ISO
    formatted date string (YYYY-MM-DD).
    """
    if not isinstance(statement_date, str):
        statement_date = statement_date.isoformat()

    query = (
        "SELECT shares_available FROM director_restricted_stock_available "
        "WHERE as_of = ?"
    )
    return _fetch_one(query, (statement_date,))
