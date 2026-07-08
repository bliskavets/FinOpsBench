import argparse
import sqlite3
import os
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a more elaborate SQLite database than the minimal version.  The goal is
NOT to give away the answer straight-forwardly – instead, the information is
now split across multiple tables and several additional, irrelevant properties
are inserted as potential distractions.

Schema (overview)
=================
1. properties
   -------------
   property_id   INTEGER PRIMARY KEY
   name          TEXT            -- e.g. "NJ Industrial Warehouses"
   category      TEXT            -- e.g. "industrial", "office", "retail"
   state         TEXT            -- US state code (for flavour only)

2. rent_stats
   ------------
   property_id   INTEGER  (FK -> properties)
   year          INTEGER
   avg_rent_psf  REAL     -- average annual rent (USD / ft²)
   PRIMARY KEY (property_id, year)

3. occupancy_stats   (pure distraction for this particular task)
   -----------------
   property_id   INTEGER  (FK)
   year          INTEGER
   occupancy_pct REAL
   PRIMARY KEY (property_id, year)

Even though only the rent_stats for one specific property are needed to solve
our question, we also add ~10 random commercial/office/retail properties with
fully-populated stats to increase the search space.
"""

# Data for the target property whose rent delta is the answer
TARGET_PROPERTY = {
    "name": "NJ Industrial Warehouses",
    "category": "industrial",
    "state": "NJ",
    # year -> (avg_rent, occupancy)
    "stats": {
        2002: (3.89, 100.0),
        2003: (3.86, 88.0),
        2004: (3.96, 88.0),
        2005: (4.19, 100.0),
        2006: (4.17, 96.9),
    },
}

# Some helper lists for random dummy properties
CATEGORIES = ["office", "retail", "mixed-use", "residential", "industrial"]
STATES = [
    "NY",
    "CA",
    "TX",
    "FL",
    "IL",
    "PA",
    "OH",
    "GA",
    "NC",
    "MA",
]


def _random_property(idx: int) -> Tuple[str, str, str, dict]:
    """Generate a plausible random property with multi-year stats."""
    rnd = random.Random(idx * 12345)  # deterministic but varied
    name = f"Synthetic Property {idx}"
    category = rnd.choice(CATEGORIES)
    state = rnd.choice(STATES)

    # Produce 2002-2006 stats with vaguely realistic numbers
    base_rent = rnd.uniform(2.0, 8.0)
    base_occupancy = rnd.uniform(70.0, 100.0)
    stats = {}
    for year in range(2002, 2007):
        # year-over-year drift
        rent_change = rnd.uniform(-0.3, 0.4)
        occ_change = rnd.uniform(-5.0, 5.0)
        base_rent = max(1.0, base_rent + rent_change)
        base_occupancy = max(60.0, min(100.0, base_occupancy + occ_change))
        stats[year] = (round(base_rent, 2), round(base_occupancy, 1))

    return name, category, state, stats


def create_database(db_path: str, num_dummy_properties: int = 10):
    # Make script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema creation
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE properties (
            property_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            category    TEXT NOT NULL,
            state       TEXT NOT NULL
        );

        CREATE TABLE rent_stats (
            property_id   INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            avg_rent_psf  REAL    NOT NULL,
            PRIMARY KEY (property_id, year),
            FOREIGN KEY (property_id) REFERENCES properties(property_id)
        );

        CREATE TABLE occupancy_stats (
            property_id   INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            occupancy_pct REAL    NOT NULL,
            PRIMARY KEY (property_id, year),
            FOREIGN KEY (property_id) REFERENCES properties(property_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the target property first so its ID is predictable (1)
    # ------------------------------------------------------------------
    cur.execute(
        "INSERT INTO properties (name, category, state) VALUES (?, ?, ?);",
        (TARGET_PROPERTY["name"], TARGET_PROPERTY["category"], TARGET_PROPERTY["state"]),
    )
    target_property_id = cur.lastrowid  # expect 1

    rent_rows = []
    occ_rows = []
    for year, (rent, occ) in TARGET_PROPERTY["stats"].items():
        rent_rows.append((target_property_id, year, rent))
        occ_rows.append((target_property_id, year, occ))

    # ------------------------------------------------------------------
    # Generate & insert dummy properties (noise)
    # ------------------------------------------------------------------
    for idx in range(1, num_dummy_properties + 1):
        name, cat, state, stats = _random_property(idx)
        cur.execute(
            "INSERT INTO properties (name, category, state) VALUES (?, ?, ?);",
            (name, cat, state),
        )
        pid = cur.lastrowid
        for year, (rent, occ) in stats.items():
            rent_rows.append((pid, year, rent))
            occ_rows.append((pid, year, occ))

    # Bulk insert into stats tables
    cur.executemany(
        "INSERT INTO rent_stats (property_id, year, avg_rent_psf) VALUES (?, ?, ?);",
        rent_rows,
    )
    cur.executemany(
        "INSERT INTO occupancy_stats (property_id, year, occupancy_pct) VALUES (?, ?, ?);",
        occ_rows,
    )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# CLI helper
# ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Guarantee reproducibility
    random.seed(42)
    create_database(args.output)


if __name__ == "__main__":
    main()
