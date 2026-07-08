import sqlite3
from typing import List, Tuple, Optional

"""
Augmented toolset for interacting with the synthetic finance database that was
created by `synthetic_db_generator_augmented.py`.

The schema is intentionally richer than the minimal one:

    properties(id, name, occupied_sqft, country, city, acquired_year)
    leases(id, property_id, expiration_year, lease_type)
    business_segments(id, segment_name)
    property_segment_map(property_id, segment_id)

Only *office* leases are relevant for the question, but the DB also contains
non-office (e.g. storage) leases to serve as distractors.

The tools below are written so that the agent has to chain multiple calls to
arrive at the final answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection (read-only access is fine)."""
    # `check_same_thread=False` allows concurrent tool execution in some agents.
    return sqlite3.connect(db_path, check_same_thread=False)

# ---------------------------------------------------------------------------
# TOOL 1 – Fetch property *IDs* that match a lease-expiration criterion
# ---------------------------------------------------------------------------

def get_property_ids_with_lease_expiring(year: int, lease_type: str = "office") -> List[int]:
    """Return a list of property IDs whose **lease_type** matches and **expiration_year** == *year*.

    Parameters
    ----------
    year : int
        Target expiration year.
    lease_type : str, optional
        Type of lease to filter on (default: "office").  Passing other values
        (e.g. "storage") will yield a different set – a potential decoy.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT property_id
            FROM leases
            WHERE expiration_year = ? AND lease_type = ?
            ORDER BY property_id
            """,
            (year, lease_type),
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 2 – Retrieve occupied square footage for a property *ID*
# ---------------------------------------------------------------------------

def get_property_sqft(property_id: int) -> int:
    """Return the `occupied_sqft` figure for the given *property_id*."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT occupied_sqft
            FROM properties
            WHERE id = ?
            LIMIT 1
            """,
            (property_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Property ID not found: {property_id}")
        return int(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 3 – (Noise) Map property_id ➔ human-readable name
# ---------------------------------------------------------------------------

def get_property_name(property_id: int) -> str:
    """Return the formal name of the property corresponding to *property_id*.

    This tool is **not necessary** for computing the numeric answer but may be
    useful for explanatory answers – or could serve as a detour for an agent.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT name
            FROM properties
            WHERE id = ?
            LIMIT 1
            """,
            (property_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Property ID not found: {property_id}")
        return str(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 4 – (Decoy) List cities with any lease expiring in a given year
# ---------------------------------------------------------------------------

def list_cities_with_leases_expiring(year: int) -> List[str]:
    """Return a list of cities that have at least one lease – of any type – expiring in *year*.

    This function is **irrelevant** for the target calculation but could attract
    an unwary agent to pursue a wrong path.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT p.city
            FROM leases AS l
            JOIN properties AS p ON p.id = l.property_id
            WHERE l.expiration_year = ?
            ORDER BY p.city
            """,
            (year,),
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public export list – enables automatic tool discovery
# ---------------------------------------------------------------------------
__all__ = [
    "get_property_ids_with_lease_expiring",
    "get_property_sqft",
    "get_property_name",
    "list_cities_with_leases_expiring",
]