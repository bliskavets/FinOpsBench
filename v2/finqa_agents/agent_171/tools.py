import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper – internal cached connection so that each tool call is fast & simple
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    conn = getattr(_get_conn, "_cached_conn", None)
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
        setattr(_get_conn, "_cached_conn", conn)
    return conn

# ---------------------------------------------------------------------------
# TOOL 1 – Retrieve doors for a specific location on a specific snapshot date
# ---------------------------------------------------------------------------

def get_doors_for_location_on_date(location: str, as_of: str) -> int:
    """
    Return the number of wholesale segment "doors" (points of sale) that
    belonged to the given geographic *location* on the specified *as_of* date.

    Parameters
    ----------
    location : str
        Geographic area name (e.g., "Europe", "United States and Canada").
    as_of : str (ISO-8601 date, e.g., "2010-04-03")

    Returns
    -------
    int
        Doors count for that location on that date.  Raises ValueError if the
        record does not exist.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT doors FROM wholesale_doors WHERE lower(location)=lower(?) AND as_of = ?""",
        (location, as_of),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data found for location '{location}' on date '{as_of}'."
        )
    return row[0]

# ---------------------------------------------------------------------------
# TOOL 2 – Retrieve total doors across all locations on a specific date
# ---------------------------------------------------------------------------

def get_total_doors_on_date(as_of: str) -> int:
    """
    Return the *total* number of wholesale doors worldwide that existed on the
    given snapshot date.  Internally this looks up the row whose location is
    recorded as "Total".

    Parameters
    ----------
    as_of : str (ISO-8601 date)

    Returns
    -------
    int
        Total doors count for that date.
    """
    return get_doors_for_location_on_date("Total", as_of)

# ---------------------------------------------------------------------------
# TOOL 3 – (Auxiliary) List all geographies available for a snapshot date
# ---------------------------------------------------------------------------

def list_locations_for_date(as_of: str) -> List[str]:
    """
    Provide a list of all geographic locations available in the database for
    the given snapshot date.  This can help an agent discover which locations
    exist before requesting individual counts.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT location FROM wholesale_doors WHERE as_of = ? AND lower(location) <> 'total'",
        (as_of,),
    )
    return [row[0] for row in cur.fetchall()]