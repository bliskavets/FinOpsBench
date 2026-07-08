import sqlite3
from typing import List, Tuple, Dict

"""
A higher-level façade that exposes *selectively scoped* helper functions over the
augmented SQLite database produced by `synthetic_db_generator_augmented.py`.

The idea is to give an agent granular primitives that, when combined, allow the
correct answer to be reached – but only after more than one hop.  Nothing here
returns the solution outright; the agent must chain together several calls and
perform a small amount of reasoning locally.
"""

DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Low-level helpers (not exposed via the __all__ list intentionally)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public TOOLING API – those are the call surfaces available to the agent
# ---------------------------------------------------------------------------
__all__ = [
    "list_grant_types",
    "get_type_id_by_name",
    "list_grants_for_year",
    "get_grant_details",
    "get_vesting_bounds",
    # supplementary / potentially distracting helpers
    "get_average_fair_value_for_year",
    "get_total_fair_value_by_type_for_year",
]

# ------------- Grant type helpers ------------------------------------------------

def list_grant_types() -> List[Tuple[int, str]]:
    """Return a list of all available grant type IDs with their human names.

    Example return format::
        [(1, 'restricted_stock_and_rsu'), (2, 'performance_shares'), ...]
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT type_id, type_name FROM grant_types ORDER BY type_id;")
    rows = cur.fetchall()
    conn.close()
    return [(int(r[0]), r[1]) for r in rows]


def get_type_id_by_name(type_name: str) -> int:
    """Map *type_name* → type_id. Raises if the name does not exist."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT type_id FROM grant_types WHERE type_name = ?;", (type_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown grant type name: {type_name}")
    return int(row[0])

# ------------- Grants table helpers ----------------------------------------------

def list_grants_for_year(year: int) -> List[int]:
    """Return a list of *grant_id* values recorded for the specified fiscal year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT grant_id FROM grants WHERE grant_year = ?;", (year,))
    rows = cur.fetchall()
    conn.close()
    return [int(r[0]) for r in rows]


def get_grant_details(grant_id: int) -> Dict[str, int | float]:
    """Return a dictionary with base information for *grant_id*.

    Keys returned:
        - grant_year (int)
        - type_id (int)
        - fair_value_mil (float)
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT grant_year, grant_type_id, fair_value_mil
          FROM grants
         WHERE grant_id = ?;
        """,
        (grant_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No grant with id={grant_id}")
    return {
        "grant_year": int(row[0]),
        "type_id": int(row[1]),
        "fair_value_mil": float(row[2]),
    }

# ------------- Vesting information helpers ---------------------------------------

def get_vesting_bounds(grant_id: int) -> Tuple[int, int]:
    """Return (low_years, high_years) vesting term for the given *grant_id*."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT low_years, high_years FROM vesting_terms WHERE grant_id = ?;",
        (grant_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No vesting record for grant_id={grant_id}")
    return int(row[0]), int(row[1])

# ------------- Supplementary (and possibly distracting) helpers -------------------

def get_average_fair_value_for_year(year: int) -> float:
    """Return the average *fair_value_mil* for *all* grants in the supplied year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT AVG(fair_value_mil) FROM grants WHERE grant_year = ?;", (year,))
    val = cur.fetchone()[0]
    conn.close()
    if val is None:
        raise ValueError(f"No grants recorded for year {year}")
    return float(val)


def get_total_fair_value_by_type_for_year(year: int, type_name: str) -> float:
    """Return the *aggregate* fair value (in millions) for a given grant type & year.

    Note: When multiple grants exist for a particular (year, type) combo this
    value diverges from the single-grant figure required for the target task –
    making it an intentionally ambiguous datapoint that may lure less careful
    agents into error.
    """
    type_id = get_type_id_by_name(type_name)
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT SUM(fair_value_mil) FROM grants WHERE grant_year = ? AND grant_type_id = ?;",
        (year, type_id),
    )
    val = cur.fetchone()[0]
    conn.close()
    if val is None:
        raise ValueError(f"No grants for (year={year}, type='{type_name}')")
    return float(val)