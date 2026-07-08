import os
import sqlite3
from typing import List, Tuple, Optional

# Default location for the database that the generator writes.
# Can be overridden by setting the environment variable ``SYNTHETIC_DB_PATH``.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a read-only connection to the SQLite database."""
    # URI mode ensures the database is opened read-only and will raise if it does not exist.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#                              TOOL DEFINITIONS
# ---------------------------------------------------------------------------


def get_available_entities() -> List[str]:
    """
    Return a list with the exact names of all entities that have cumulative return
    records in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT entity FROM cumulative_returns ORDER BY entity")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_cumulative_return(entity: str, year: int) -> Optional[float]:
    """
    Given an entity name (case insensitive) and a year, return the cumulative
    value (assuming the $100 initial investment) for that year.

    If the entity/year pair does not exist, ``None`` is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cumulative_value
              FROM cumulative_returns
             WHERE LOWER(entity) = LOWER(?)
               AND year = ?
            """,
            (entity, year),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


__all__ = [
    "get_available_entities",
    "get_cumulative_return",
]
