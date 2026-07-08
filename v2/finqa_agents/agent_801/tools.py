import sqlite3
from typing import List, Tuple, Optional

"""
A minimal but useful set of tools for querying the synthetic_finance.db
created by synthetic_db_generator.py.  Each tool is an abstraction on
 top of the database – direct SQL access is *not* exposed to the agent.

Current question to solve (for context, **NOT** embedded in the tools for
execution logic):
    "As of December 31, 2015 what was the ratio of the square footage in
     Alpharetta Georgia to Jersey City New Jersey?"

The answer can be reached by two independent tool calls followed by a
simple arithmetic operation performed by the agent.
"""

_DB_PATH = "synthetic_finance.db"


def _query_single_value(sql: str, params: Tuple) -> Optional[int]:
    """Internal helper to fetch a single integer value from the DB."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return None
        return int(row[0])
    finally:
        conn.close()


def get_square_footage(location: str, as_of_date: str = "2015-12-31") -> int:
    """
    Return the net square footage for a given facility `location` as of the
    specified `as_of_date` (ISO format YYYY-MM-DD).

    Example use:
        sqft = get_square_footage("alpharetta georgia", "2015-12-31")
    """
    sql = (
        "SELECT square_footage FROM facilities "
        "WHERE lower(location) = lower(?) AND as_of_date = ?"
        " LIMIT 1;"
    )
    result = _query_single_value(sql, (location, as_of_date))
    if result is None:
        raise ValueError(
            f"No square footage data found for location '{location}' on {as_of_date}."
        )
    return result


def list_facilities(as_of_date: str = "2015-12-31") -> List[Tuple[str, int]]:
    """
    Return a list of tuples (location, square_footage) for all facilities
    that have records on the given `as_of_date`.
    This tool might help an agent explore which locations exist before
    narrowing down to specific queries.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(
            "SELECT location, square_footage FROM facilities WHERE as_of_date = ?;",
            (as_of_date,),
        )
        rows = [(loc, int(sqft)) for loc, sqft in cur.fetchall()]
    finally:
        conn.close()
    return rows

# The list of objects to be exposed when importing * from tools.py
__all__ = [
    "get_square_footage",
    "list_facilities",
]