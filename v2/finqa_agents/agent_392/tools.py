import os
import sqlite3
from typing import List, Union

# -----------------------------------------------------------------------------
# Tools for interacting with the synthetic_finance.db database *indirectly*.
# -----------------------------------------------------------------------------
# NOTE:  No function in this file exposes raw SQL to an agent.  Every function
#        is a small, human-readable abstraction giving just enough information
#        to let the agent build a reasoning chain that eventually leads to the
#        correct answer.
# -----------------------------------------------------------------------------

DB_PATH = os.getenv("SYN_DB_PATH", "synthetic_finance.db")


# ------------------------------  INTERNAL  ----------------------------------

def _open_conn():
    """Return a read-only SQLite connection to the finance DB."""
    # `uri=True` + immutable=1 opens the DB read-only which is safer for tools.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ------------------------------  TOOLS  -------------------------------------

def list_all_regions() -> List[str]:
    """
    Return a list with the names of all regions present in the database.

    Example return value:
        ["u.s.", "e.g.", "other africa", "total africa", "other international"]
    """
    conn = _open_conn()
    try:
        cur = conn.execute("SELECT DISTINCT region FROM net_undeveloped_acreage ORDER BY region;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_regions_containing(keyword: str) -> List[str]:
    """
    Return all region names that contain the provided keyword (case-insensitive).

    This is useful, for example, to obtain every region that contains the word
    "africa" in its name.
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            """
            SELECT DISTINCT region
            FROM   net_undeveloped_acreage
            WHERE  LOWER(region) LIKE '%' || LOWER(?) || '%'
            ORDER BY region;
            """,
            (keyword,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_acres_thousands(region: str, year: int) -> Union[int, None]:
    """
    Return the net undeveloped acres (in thousands) for the given region and
    year.  If no record exists the function returns None.
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            """SELECT acres_thousand
               FROM   net_undeveloped_acreage
               WHERE  LOWER(region) = LOWER(?) AND year = ?;""",
            (region, year),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()
