import os
import sqlite3
from typing import List

# Path to the SQLite database.  By default we assume it lives in the current
# working directory and is named ``synthetic_finance.db``.
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Internal helper that returns a read-only connection to the database."""
    # We open the database in read-only mode to prevent tools from mutating it.
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Make sure the synthetic "
            f"database has been generated before using the tools."
        )
    # URI mode with read-only flag keeps the DB safe.
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_all_regions() -> List[str]:
    """Return a list of all geographic regions that have at least one facility.

    The regions are derived from the ``region_facility_totals`` table.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT region FROM region_facility_totals ORDER BY region;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_facility_count_for_region(region: str) -> int:
    """Return the number of manufacturing facilities that belong to *region*.

    Parameters
    ----------
    region : str
        Region name (case-insensitive). Example values: "EU", "ASIA".
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT facility_count
            FROM region_facility_totals
            WHERE UPPER(region) = UPPER(?)
            """,
            (region,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Region '{region}' not found in the database.")
    return int(row[0])


def get_total_facility_count() -> int:
    """Return the total number of manufacturing facilities world-wide."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT SUM(facility_count) FROM region_facility_totals;")
        total, = cur.fetchone()
    return int(total)
