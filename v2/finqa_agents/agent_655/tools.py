import sqlite3
from typing import List, Union

"""
Tools for interacting with the synthetic finance database (minimal edition).
Each tool is purposely narrowly-scoped so that an agent needs to combine several
of them (multi-hop) to arrive at the final answer.

All numbers are returned exactly as stored in the database (float, **in millions
of dollars**).  Any percentage or additional math must be performed by the
caller.
"""

DATABASE_FILE = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (kept private)
# ---------------------------------------------------------------------------


def _fetch_one(query: str, params: tuple) -> Union[float, List[str]]:
    """Internal helper to fetch a single row / value from the DB."""
    with sqlite3.connect(DATABASE_FILE) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the given parameters")
        # If the row has only one column, return that scalar; else return list
        return row[0] if len(row) == 1 else list(row)


# ---------------------------------------------------------------------------
# Public tools to be exposed to the agent
# ---------------------------------------------------------------------------


def get_net_cash_from_financing(year: int) -> float:
    """Return the *signed* net cash provided by (or used for) financing activities for the given fiscal year."""
    query = "SELECT net_cash_financing FROM cash_flow_financing WHERE year = ?;"
    return _fetch_one(query, (year,))


def list_financing_activity_types(year: int) -> List[str]:
    """Return a list of all financing activity type names recorded for the specified year."""
    query = "SELECT activity FROM financing_activity_details WHERE year = ?;"
    return _fetch_one(query, (year,))


def get_amount_for_activity(year: int, activity_name: str) -> float:
    """Return the cash amount (always positive) attributed to the given financing activity in the specified year."""
    query = (
        "SELECT amount FROM financing_activity_details "
        "WHERE year = ? AND activity = ?;"
    )
    return _fetch_one(query, (year, activity_name))


def absolute_value(number: float) -> float:
    """Utility tool – returns the absolute (non-negative) value of the provided number."""
    return abs(number)


__all__ = [
    "get_net_cash_from_financing",
    "list_financing_activity_types",
    "get_amount_for_activity",
    "absolute_value",
]
