#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

An "augmented" version of the synthetic-database builder that deliberately
introduces additional structure and many more (distracting) rows so that the
logical path to the final answer is longer and harder to discover.

Schema
------
1. segments
   • id         INTEGER  PRIMARY KEY AUTOINCREMENT
   • name       TEXT     UNIQUE NOT NULL

2. business_units
   • id         INTEGER  PRIMARY KEY AUTOINCREMENT
   • segment_id INTEGER  NOT NULL  REFERENCES segments(id)
   • name       TEXT     NOT NULL

3. unit_sales
   • year            INTEGER  NOT NULL
   • unit_id         INTEGER  NOT NULL  REFERENCES business_units(id)
   • sales_millions  INTEGER  NOT NULL
   • PRIMARY KEY (year, unit_id)

The information required for the target question is stored in the rows for the
segment “specialty businesses and other”.  That segment consists of three
business units – Chemicals, European Distribution, and Other Divested Ops –
whose 2005 sales sum to $915 million.  Chemicals alone contributes $692 million.

Many extra segments / units / years are inserted to increase the search space
and make heuristic strategies more likely to fail.

Usage
-----
$ python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ----------------------------------------------------------------------------
# Canonical figures taken from the narrative (all numbers are in millions)
# ----------------------------------------------------------------------------
SPECIALTY_2005_TOTAL = 915  # target denominator
CHEMICALS_2005       = 692  # target numerator

# We split the remaining $223 million across two other units just for realism.
EU_DIST_2005 = 150  # European Distribution  (irrelevant to the answer)
OTHER_2005   = SPECIALTY_2005_TOTAL - CHEMICALS_2005 - EU_DIST_2005  # = 73

# Historical years (not needed for the answer but good distractors)
SPECIALTY_2004_TOTAL = 1120
SPECIALTY_2003_TOTAL = 1235

CHEMICALS_2004 = 672
CHEMICALS_2003 = 625

# Simple splits for the other units so that sums stay consistent
EU_DIST_2004 = 230
EU_DIST_2003 = 310
OTHER_2004   = SPECIALTY_2004_TOTAL - CHEMICALS_2004 - EU_DIST_2004  # 218
OTHER_2003   = SPECIALTY_2003_TOTAL - CHEMICALS_2003 - EU_DIST_2003  # 300

# ----------------------------------------------------------------------------
# Helper routines
# ----------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS business_units (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL REFERENCES segments(id),
            name       TEXT NOT NULL,
            UNIQUE(segment_id, name)
        );

        CREATE TABLE IF NOT EXISTS unit_sales (
            year           INTEGER NOT NULL,
            unit_id        INTEGER NOT NULL REFERENCES business_units(id),
            sales_millions INTEGER NOT NULL,
            PRIMARY KEY (year, unit_id)
        );
        """
    )
    conn.commit()


def _insert_many(cur, query: str, rows: List[Tuple]):
    cur.executemany(query, rows)


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Insert segments
    # ---------------------------------------------------------------------
    segment_names = [
        "specialty businesses and other",
        "wood products",
        "industrial packaging",
    ]
    cur.executemany("INSERT OR IGNORE INTO segments(name) VALUES (?);",
                    [(n,) for n in segment_names])

    # Helper to fetch segment id
    def seg_id(name: str) -> int:
        cur.execute("SELECT id FROM segments WHERE name = ?;", (name,))
        return cur.fetchone()[0]

    specialty_id = seg_id("specialty businesses and other")
    wood_id      = seg_id("wood products")

    # ---------------------------------------------------------------------
    # Insert business units
    # ---------------------------------------------------------------------
    specialty_units = [
        (specialty_id, "Chemicals"),
        (specialty_id, "European Distribution"),
        (specialty_id, "Other Divested Ops"),
    ]
    wood_units = [
        (wood_id, "Lumber"),
        (wood_id, "Plywood"),
    ]

    _insert_many(cur,
                 "INSERT OR IGNORE INTO business_units(segment_id, name) VALUES (?, ?);",
                 specialty_units + wood_units)

    # Helper to fetch unit id
    def unit_id(unit_name: str) -> int:
        cur.execute("SELECT id FROM business_units WHERE name = ?;", (unit_name,))
        return cur.fetchone()[0]

    # ---------------------------------------------------------------------
    # Insert sales data (only some rows are needed for reasoning, others are noise)
    # ---------------------------------------------------------------------
    rows: List[Tuple[int, int, int]] = []

    # Specialty – 2005 (essential rows)
    rows.extend([
        (2005, unit_id("Chemicals"),             CHEMICALS_2005),
        (2005, unit_id("European Distribution"),  EU_DIST_2005),
        (2005, unit_id("Other Divested Ops"),     OTHER_2005),
    ])

    # Specialty – 2004 & 2003 (distractors)
    rows.extend([
        (2004, unit_id("Chemicals"),             CHEMICALS_2004),
        (2004, unit_id("European Distribution"),  EU_DIST_2004),
        (2004, unit_id("Other Divested Ops"),     OTHER_2004),
        (2003, unit_id("Chemicals"),             CHEMICALS_2003),
        (2003, unit_id("European Distribution"),  EU_DIST_2003),
        (2003, unit_id("Other Divested Ops"),     OTHER_2003),
    ])

    # Wood products segment (irrelevant noise)
    rows.extend([
        (2005, unit_id("Lumber"), 1600),
        (2005, unit_id("Plywood"), 800),
        (2004, unit_id("Lumber"), 1500),
        (2004, unit_id("Plywood"), 750),
    ])

    _insert_many(cur, "INSERT OR REPLACE INTO unit_sales(year, unit_id, sales_millions) VALUES (?,?,?);", rows)

    conn.commit()


# ----------------------------------------------------------------------------
# Main entry-point
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path('.'):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Recreate the file from scratch each time for determinism.
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_tables(conn)
        populate_data(conn)

    print(f"[INFO] Augmented synthetic DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
