import sqlite3
from typing import Optional

# Path to the sqlite database that the synthetic_db_generator.py script creates.
# If the caller wants to use a different database file it can pass it explicitly
# to each tool via the optional `db_path` parameter.
DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: str) -> sqlite3.Connection:
    """Internal helper to get a read-only connection to the sqlite database."""
    # URI mode with immutable flag makes the DB read-only; if that is not
    # supported by the local sqlite build it silently falls back to normal.
    try:
        return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(db_path)


def get_total_floor_space_of_segment(segment_name: str, db_path: Optional[str] = None) -> float:
    """
    Return the total square feet (in millions) of floor space that belong to the
    specified business segment.

    Parameters
    ----------
    segment_name : str
        The exact name of the business segment (case-insensitive match).
    db_path : str, optional
        Path to the sqlite database. If not provided the default synthetic
        database path is used.
    """
    conn = _get_connection(db_path or DEFAULT_DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT total FROM floor_space_by_segment
        WHERE lower(segment) = lower(?)
        """,
        (segment_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found in the database")
    return row[0]


def get_overall_floor_space(db_path: Optional[str] = None) -> float:
    """
    Return the grand total of square feet (in millions) across all business
    segments.

    This function sums the `total` column over every row in the database.
    """
    conn = _get_connection(db_path or DEFAULT_DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT SUM(total) FROM floor_space_by_segment")
    total, = cur.fetchone()
    return total
