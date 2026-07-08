import argparse
import random
import sqlite3
from pathlib import Path
from typing import Optional, Tuple, Set

"""
Augmented Synthetic DB generator (FIXED VERSION)
================================================
This file corrects the issues that prevented the previous augmented database
from being built:

1. **Duplicate facility_code values** – the original implementation could
   create repeated codes because it relied on `random.randint` without any
   collision-checking.  We now keep a global registry of generated codes and
   guarantee uniqueness.
2. **Capacity generation for distractor assets** – the earlier code sometimes
   passed `(low=None, high=None)` which broke `random.uniform`.  The helper now
   supports three modes:
     •   ``capacity_range is None`` → capacity stored as NULL
     •   ``low is None or high is None`` → capacity stored as NULL
     •   otherwise ``random.uniform(low, high)`` as before.

With these fixes the script is deterministic (fixed RNG seed) and will always
successfully build the SQLite database without violating constraints.
"""

# ---------------------------------------------------------------------------
# Configuration & globals
# ---------------------------------------------------------------------------
RNG_SEED = 42  # Allows reproducible tests / grading
random.seed(RNG_SEED)

# Keep track of *all* codes generated across types
_GENERATED_CODES: Set[str] = set()


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _unique_code(prefix: str, width: int = 3) -> str:
    """Return a facility code that is unique across the *entire* DB build.

    The function keeps sampling `(1..10**width-1)` until an unused code is
    found, then registers it in the global set and returns it.
    """
    max_val = 10 ** width - 1
    while True:
        candidate = f"{prefix}-{random.randint(1, max_val):0{width}d}"
        if candidate not in _GENERATED_CODES:
            _GENERATED_CODES.add(candidate)
            return candidate


def _maybe_capacity(range_: Optional[Tuple[Optional[float], Optional[float]]]) -> Optional[float]:
    """Generate a capacity value or return None for NULLs.

    • ``range_ is None`` → NULL
    • either boundary is ``None``          → NULL
    • otherwise random.uniform(boundaries) → rounded float
    """
    if range_ is None:
        return None
    low, high = range_
    if low is None or high is None:
        return None
    return round(random.uniform(low, high), 2)


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS facility_categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS facility_types (
            type_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL REFERENCES facility_categories(category_id),
            type_name   TEXT    UNIQUE NOT NULL,
            is_in_scope INTEGER DEFAULT 1  -- 1=yes, 0=no
        );

        CREATE TABLE IF NOT EXISTS facilities (
            facility_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id        INTEGER NOT NULL REFERENCES facility_types(type_id),
            facility_code  TEXT UNIQUE NOT NULL,
            capacity_mmbbl REAL
        );

        CREATE TABLE IF NOT EXISTS facility_aggregates (
            type_id        INTEGER PRIMARY KEY REFERENCES facility_types(type_id),
            facility_count INTEGER NOT NULL
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_category(cur, name: str) -> int:
    cur.execute("INSERT INTO facility_categories (category_name) VALUES (?)", (name,))
    return cur.lastrowid


def _insert_type(cur, category_id: int, name: str, in_scope: bool = True) -> int:
    cur.execute(
        """
        INSERT INTO facility_types (category_id, type_name, is_in_scope)
        VALUES (?, ?, ?)
        """,
        (category_id, name, int(in_scope)),
    )
    return cur.lastrowid


def _bulk_insert_facilities(
    cur,
    type_id: int,
    qty: int,
    code_prefix: str,
    capacity_range: Optional[Tuple[Optional[float], Optional[float]]] = (1.0, 100.0),
):
    """Insert *qty* rows into `facilities` table ensuring code uniqueness."""

    rows = [
        (
            type_id,
            _unique_code(code_prefix),
            _maybe_capacity(capacity_range),
        )
        for _ in range(qty)
    ]

    cur.executemany(
        "INSERT INTO facilities (type_id, facility_code, capacity_mmbbl) VALUES (?,?,?)",
        rows,
    )


def _populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1️⃣  Categories ------------------------------------------------------
    storage_cat = _insert_category(cur, "Storage")
    vessel_cat = _insert_category(cur, "Vessel")
    pipeline_cat = _insert_category(cur, "Pipeline")
    misc_cat = _insert_category(cur, "Misc")

    # 2️⃣  Facility types ---------------------------------------------------
    liquids_t_id = _insert_type(cur, storage_cat, "Liquids Terminal", True)
    bulk_t_id = _insert_type(cur, storage_cat, "Bulk Terminal", True)
    jones_t_id = _insert_type(cur, vessel_cat, "Jones Act Tanker", True)

    gas_pipe_id = _insert_type(cur, pipeline_cat, "Gas Pipeline", False)
    lng_dock_id = _insert_type(cur, misc_cat, "LNG Export Dock", False)
    co2_site_id = _insert_type(cur, misc_cat, "CO2 Injection Site", False)

    # 3️⃣  Facilities -------------------------------------------------------
    _bulk_insert_facilities(cur, liquids_t_id, 52, "LQ", (50.0, 150.0))
    _bulk_insert_facilities(cur, bulk_t_id, 34, "BK", (10.0, 500.0))
    _bulk_insert_facilities(cur, jones_t_id, 16, "JT", (1.0, 5.0))

    # Distractors (capacities stored as NULL) -----------------------------
    _bulk_insert_facilities(cur, gas_pipe_id, 20, "GP", None)
    _bulk_insert_facilities(cur, lng_dock_id, 5, "LD", None)
    _bulk_insert_facilities(cur, co2_site_id, 12, "CS", None)

    conn.commit()

    # 4️⃣  Materialise aggregates -----------------------------------------
    cur.execute(
        """
        INSERT OR REPLACE INTO facility_aggregates (type_id, facility_count)
        SELECT type_id, COUNT(*)
          FROM facilities
         GROUP BY type_id
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Build the augmented synthetic finance DB (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        _populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
