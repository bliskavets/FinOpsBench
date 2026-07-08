import os
import sqlite3
from typing import List, Optional

# Utility to obtain the path to the SQLite database.  In evaluation, the environment
# variable `SYNTHETIC_DB_PATH` will be set; otherwise default to local file name that
# the synthetic_db_generator produced.
DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Internal helper that returns a read-only connection to the SQLite DB."""
    # The URI format with `mode=ro` prevents accidental writes during tool use.
    uri_path = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# ---------------------------------------------------------------------------
# Main tools that the agent can call
# ---------------------------------------------------------------------------

def list_aircraft_types_by_manufacturer(manufacturer: str) -> List[str]:
    """
    Return a list of aircraft_type strings for the given manufacturer name.

    Example usage:
        list_aircraft_types_by_manufacturer("airbus") -> ["airbus a319", "airbus a320", ...]

    The function performs a case-insensitive match where `aircraft_type` starts
    with the supplied manufacturer name.
    """
    manufacturer = manufacturer.lower().strip()
    pattern = f"{manufacturer}%"  # SQLite LIKE wildcard pattern

    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT aircraft_type
            FROM fleet
            WHERE lower(aircraft_type) LIKE ?
            ORDER BY aircraft_type
            """,
            (pattern,),
        )
        rows = [r[0] for r in cur.fetchall()]

    return rows


def get_avg_seating_capacity_by_aircraft_type(aircraft_type: str) -> Optional[int]:
    """
    Return the average_seating_capacity for a specific aircraft_type.

    If the aircraft_type is not found, returns None.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT average_seating_capacity
            FROM fleet
            WHERE lower(aircraft_type) = ?
            """,
            (aircraft_type.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return int(row[0])