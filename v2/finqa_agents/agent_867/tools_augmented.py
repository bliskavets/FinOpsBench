import os
import sqlite3
from typing import List, Dict, Optional

# Default location for the database that the generator writes.
# Can be overridden by setting the environment variable ``SYNTHETIC_DB_PATH``.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a read-only connection to the SQLite database."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#                               INTERNAL UTILS
# ---------------------------------------------------------------------------

def _company_id(cur: sqlite3.Cursor, company_name: str) -> Optional[int]:
    cur.execute("SELECT id FROM companies WHERE LOWER(name)=LOWER(?)", (company_name,))
    row = cur.fetchone()
    return None if row is None else int(row[0])


def _peer_group_id(cur: sqlite3.Cursor, group_name: str) -> Optional[int]:
    cur.execute("SELECT id FROM peer_groups WHERE LOWER(name)=LOWER(?)", (group_name,))
    row = cur.fetchone()
    return None if row is None else int(row[0])


# ---------------------------------------------------------------------------
#                               TOOL DEFINITIONS
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """
    Return an alphabetically sorted list of all company names stored in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def list_all_peer_groups() -> List[str]:
    """
    Return an alphabetically sorted list of all peer-group names.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM peer_groups ORDER BY name")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_company_cumulative_return(company_name: str, year: int) -> Optional[float]:
    """
    Return the cumulative total-return value for *company_name* at *year*.
    If the pair is missing in the DB, ``None`` is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cid = _company_id(cur, company_name)
        if cid is None:
            return None
        cur.execute(
            """
            SELECT cumulative_value
              FROM cumulative_returns
             WHERE company_id = ? AND year = ?
            """,
            (cid, year),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_peer_group_members(group_name: str, year: int) -> List[str]:
    """
    Return a list with the names of all companies that belong to *group_name*
    during *year* (membership is defined by start_year/end_year in the DB).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        pgid = _peer_group_id(cur, group_name)
        if pgid is None:
            return []
        cur.execute(
            """
            SELECT c.name
              FROM peer_group_members pm
              JOIN companies c ON c.id = pm.company_id
             WHERE pm.peer_group_id = ?
               AND pm.start_year <= ?
               AND (pm.end_year IS NULL OR pm.end_year >= ?)
             ORDER BY c.name
            """,
            (pgid, year, year),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_peer_group_average_cumulative_return(group_name: str, year: int) -> Optional[float]:
    """
    Compute the arithmetic mean of the cumulative-return values for all members
    of *group_name* in *year*. Returns ``None`` if the group has no members or no
    return data for that year.
    """
    members = get_peer_group_members(group_name, year)
    if not members:
        return None

    values = [r for r in (_safe_get(member, year) for member in members) if r is not None]
    if not values:
        return None
    return sum(values) / len(values)


def _safe_get(company_name: str, year: int) -> Optional[float]:
    # helper that catches None silently
    return get_company_cumulative_return(company_name, year)


# -------------------------------
#  Some distracting utilities
# -------------------------------

def get_random_financial_quote() -> str:
    """Return a random famous Wall-Street quote (not useful for the task)."""
    import random

    quotes = [
        "The stock market is filled with individuals who know the price of everything, but the value of nothing. – Philip Fisher",
        "In investing, what is comfortable is rarely profitable. – Robert Arnott",
        "Know what you own, and know why you own it. – Peter Lynch",
    ]
    return random.choice(quotes)


__all__ = [
    "list_all_companies",
    "list_all_peer_groups",
    "get_company_cumulative_return",
    "get_peer_group_members",
    "get_peer_group_average_cumulative_return",
    "get_random_financial_quote",  # noisy helper
]