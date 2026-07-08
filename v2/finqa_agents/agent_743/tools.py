import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Default location that the db-generator writes to


def _get_connection(db_path: str = DB_PATH):
    """Internal helper to create a read-only SQLite connection."""
    # SQLite does not have an explicit read-only flag that is cross-platform. We
    # simply open the DB for reading – the agent never receives the connection
    # object, only the results returned by ​our abstractions.
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Public tool functions – these are the ONLY entry points exposed to the agent.
# ---------------------------------------------------------------------------

def list_indices() -> List[str]:
    """Return the list of all index names available in the database."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT index_name FROM index_performance")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_years_for_index(index_name: str) -> List[int]:
    """Return the list of years for which the given index has performance data."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM index_performance WHERE index_name = ? ORDER BY year",
            (index_name,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_index_value(index_name: str, year: int) -> float:
    """Return the performance value for a specific index in a given year.

    The returned figure represents the cumulative total return of a $100
    investment made on December 31, 2012 and held through the requested year.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM index_performance
            WHERE index_name = ? AND year = ?
            """,
            (index_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No performance data found for index '{index_name}' in year {year}."
            )
        return float(row[0])
    finally:
        conn.close()
