"""Collection of higher-level helper tools that sit on top of the augmented
synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.

All tools expose *semantic* operations – the agent does not manipulate SQL
or table/column names directly.  Instead, it calls descriptive Python
functions.  Some tools intentionally expose partial information or
information that can lead to a wrong path so that multi-hop reasoning is
required.
"""

import os
import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect():
    """Return a read-only sqlite3 connection to the synthetic database."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at {_DB_PATH}. "
            "Run the generator before using the tools."
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Constants shared across several tools
# ---------------------------------------------------------------------------

# The disclosure states that only these 3 facility types represent *real*
# manufacturing capacity.  The constant is intentionally exposed so that the
# agent has to call this helper (rather than hard-coding the mapping).
_MANUFACTURING_TYPES = {
    "FULLY_INTEGRATED",
    "MAKE_PACK",
    "OTHER",
}

# ---------------------------------------------------------------------------
# Tool definitions (public API)
# ---------------------------------------------------------------------------

def list_region_codes() -> List[str]:
    """Return the list of *active* region codes present in the database."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute("""
            SELECT code
            FROM regions
            WHERE is_active = 1
            ORDER BY code;
        """)
        return [row[0] for row in cur.fetchall()]


def get_facility_ids_for_region(region_code: str, include_inactive: bool = False) -> List[int]:
    """Return a list of facility IDs that belong to *region_code*.

    Warehouses and manufacturing plants are *both* returned – the caller has
    to look at each facility's type to decide whether it should be counted.
    """
    with _connect() as con:
        cur = con.cursor()
        query = (
            "SELECT id FROM facilities WHERE region_id = "
            "(SELECT id FROM regions WHERE code = ? AND is_active = 1)"
        )
        if not include_inactive:
            query += " AND is_active = 1"
        cur.execute(query, (region_code,))
        return [row[0] for row in cur.fetchall()]


def get_facility_type_code(facility_id: int) -> str:
    """Return the *code* of the facility_type associated with *facility_id*."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT ft.code
            FROM facilities AS f
            JOIN facility_types AS ft ON ft.id = f.type_id
            WHERE f.id = ?;
            """,
            (facility_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility id {facility_id} not found.")
        return row[0]


def list_all_facility_type_codes() -> List[str]:
    """Return all known facility type codes (manufacturing or not)."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT code FROM facility_types ORDER BY code;")
        return [r[0] for r in cur.fetchall()]


def manufacturing_type_codes() -> List[str]:
    """Return the list of facility type codes that count as *manufacturing*.

    The information comes from the public disclosure.  This helper is useful
    for agents – they should not assume any mapping but instead query it.
    """
    return sorted(_MANUFACTURING_TYPES)


def count_manufacturing_facilities_in_region(region_code: str) -> int:
    """Return how many *manufacturing* facilities belong to *region_code*.

    Warehouses or dormant sites are excluded.  This is a convenience wrapper
    around the lower-level tools; an agent *could* decide to call the
    granular tools instead.  Providing this higher-level abstraction offers
    alternative reasoning paths.
    """
    facility_ids = get_facility_ids_for_region(region_code, include_inactive=False)
    mfg_types = _MANUFACTURING_TYPES
    return sum(
        1 for fid in facility_ids if get_facility_type_code(fid) in mfg_types
    )


def total_manufacturing_facility_count() -> int:
    """Return the total number of *manufacturing* facilities world-wide."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT COUNT(1) FROM facilities
            WHERE type_id IN (
              SELECT id FROM facility_types WHERE code IN ({placeholders})
            ) AND is_active = 1;
            """.format(placeholders=",".join(["?"] * len(_MANUFACTURING_TYPES))),
            list(_MANUFACTURING_TYPES),
        )
        (cnt,) = cur.fetchone()
        return cnt

# ---------------------------------------------------------------------------
# Distractor / potentially misleading helper tools
# ---------------------------------------------------------------------------


def count_all_facilities_in_region(region_code: str) -> int:
    """Return *every* active facility in the given region (warehouses included).

    Agents must be careful: if they use this number in the final percentage
    they will obtain a *wrong* answer because warehouses are counted here.
    The tool is provided on purpose to increase task complexity.
    """
    return len(get_facility_ids_for_region(region_code, include_inactive=False))


def global_facility_count_including_warehouses() -> int:
    """Return the count of *all* active facilities world-wide.

    Warehouses are included – using this tool may result in an incorrect
    percentage.  It is exposed as a decoy.
    """
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT COUNT(1) FROM facilities WHERE is_active = 1;")
        (cnt,) = cur.fetchone()
        return cnt
