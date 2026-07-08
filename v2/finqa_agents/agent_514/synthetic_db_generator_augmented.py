import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database is intentionally more complex than the minimal
version created in `synthetic_db_generator.py`.  The goal is to introduce
additional tables, relationships, and (distractor) data that an agent must
navigate while still leaving a valid, multi-hop path to derive the correct
answer.

Schema overview (all volumes are in *MMBOE* unless otherwise noted):

1. regions
   id INTEGER PRIMARY KEY
   name TEXT UNIQUE NOT NULL            -- e.g. "US", "Canada", "International"

2. reserve_summary
   year INTEGER NOT NULL                -- fiscal year
   region_id INTEGER NOT NULL           -- FK -> regions.id
   category TEXT NOT NULL               -- "PUD", "PD", "TOTAL"
   volume REAL NOT NULL                 -- reserve volume
   PRIMARY KEY (year, region_id, category)

3. reserve_movements (**distractor**) – reconciles year-over-year PUD changes
   year INTEGER NOT NULL
   region_id INTEGER NOT NULL
   movement TEXT NOT NULL               -- "extensions", "price_revisions", etc.
   volume REAL NOT NULL
   PRIMARY KEY (year, region_id, movement)

4. pud_percentage
   year INTEGER PRIMARY KEY
   pct_of_total REAL NOT NULL           -- e.g. 17.0 means 17 %

5. project_metadata (noise)
   project_id INTEGER PRIMARY KEY AUTOINCREMENT
   region_id  INTEGER NOT NULL
   name       TEXT NOT NULL
   capex_bln  REAL                      -- capital expenditure in *billions*
   first_oil  INTEGER                   -- year first brought online

Only tables (1), (2) and (4) are *needed* to answer the question, but the
others make SQL-level exploration noisier.
"""

# ------------------------------------------------------------
#  Helpers
# ------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            id    INTEGER PRIMARY KEY,
            name  TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reserve_summary (
            year      INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            category  TEXT    NOT NULL,           -- PUD, PD, TOTAL
            volume    REAL    NOT NULL,
            PRIMARY KEY (year, region_id, category),
            FOREIGN KEY (region_id) REFERENCES regions(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reserve_movements (
            year      INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            movement  TEXT    NOT NULL,
            volume    REAL    NOT NULL,
            PRIMARY KEY (year, region_id, movement),
            FOREIGN KEY (region_id) REFERENCES regions(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pud_percentage (
            year          INTEGER PRIMARY KEY,
            pct_of_total  REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS project_metadata (
            project_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id  INTEGER NOT NULL,
            name       TEXT NOT NULL,
            capex_bln  REAL,
            first_oil  INTEGER,
            FOREIGN KEY (region_id) REFERENCES regions(id)
        )
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
#  Data population helpers
# ---------------------------------------------------------------------------

def add_regions(cur) -> dict:
    region_names = ["US", "Canada", "International"]
    for rid, name in enumerate(region_names, start=1):
        cur.execute("INSERT OR REPLACE INTO regions (id, name) VALUES (?,?)", (rid, name))
    return {name: rid for rid, name in enumerate(region_names, start=1)}


def populate_reserve_summary(cur, regions_map):
    """Populate PUD, PD, and TOTAL for several years with noise."""

    # Helper to inject random noise for irrelevant years/regions
    def rnd(base: float, pct: float = 0.15):
        return round(base * (1 + random.uniform(-pct, pct)), 2)

    rows: List[Tuple[int, int, str, float]] = []

    # --- Core data needed for answer (2015 TOTAL PUD = 376) ---
    rows.extend(
        [
            (2015, regions_map["US"], "PUD", 75.0),
            (2015, regions_map["Canada"], "PUD", 301.0),
            (2015, regions_map["US"], "PD", rnd(820)),
            (2015, regions_map["Canada"], "PD", rnd(1015)),
            # TOTALs (computed) – keep for completeness; not strictly required
            (2015, regions_map["US"], "TOTAL", rnd(895)),
            (2015, regions_map["Canada"], "TOTAL", rnd(1316)),
            (2015, regions_map["International"], "PUD", rnd(22)),  # distractor
            (2015, regions_map["International"], "TOTAL", rnd(140)),
        ]
    )

    # Insert 2014 and 2016 data (noise)
    for yr in (2014, 2016):
        rows.extend(
            [
                (yr, regions_map["US"], "PUD", rnd(310 if yr == 2014 else 70)),
                (yr, regions_map["Canada"], "PUD", rnd(385 if yr == 2014 else 290)),
                (yr, regions_map["International"], "PUD", rnd(20)),
            ]
        )
        for cat in ("PD", "TOTAL"):
            rows.extend(
                [
                    (yr, regions_map["US"], cat, rnd(800)),
                    (yr, regions_map["Canada"], cat, rnd(1300)),
                    (yr, regions_map["International"], cat, rnd(150)),
                ]
            )

    cur.executemany(
        "INSERT OR REPLACE INTO reserve_summary (year, region_id, category, volume) VALUES (?,?,?,?)",
        rows,
    )


def populate_reserve_movements(cur, regions_map):
    """Purely distractor reconciliation data for PUD movements."""
    movements = [
        ("extensions", 24.0),
        ("price_revisions", -35.0),
        ("other_revisions", -120.0),
        ("developed_conversion", -182.0),
    ]
    for region in ("US", "Canada"):
        for mv, vol in movements:
            cur.execute(
                "INSERT OR REPLACE INTO reserve_movements VALUES (?,?,?,?)",
                (2015, regions_map[region], mv, vol / 2 if region == "US" else vol / 2),
            )


def populate_pud_percentage(cur):
    """Insert the textual percentage mapping (17 %)."""
    cur.execute(
        "INSERT OR REPLACE INTO pud_percentage VALUES (?,?)",
        (2015, 17.0),
    )


# ---------------------------------------------------------------------------
#  Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Destination SQLite DB file"
    )
    args = parser.parse_args()

    # Start fresh each time
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()

        # Populate the tables
        regions_map = add_regions(cur)
        populate_reserve_summary(cur, regions_map)
        populate_reserve_movements(cur, regions_map)
        populate_pud_percentage(cur)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
