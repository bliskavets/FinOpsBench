import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic-DB generator
--------------------------------
This version produces a *richer* schema than the minimal one so that the
solution path requires extra hops / joins, while the key information remains
present.

Schema
======
1. regions
    id INTEGER PRIMARY KEY
    name TEXT UNIQUE NOT NULL            -- e.g. "US Onshore", "North America"

2. reserve_types
    id INTEGER PRIMARY KEY
    name TEXT UNIQUE NOT NULL            -- e.g. "Proved Undeveloped",
                                           "Proved Developed"

3. reserves
    region_id       INTEGER NOT NULL     -- FK to regions.id
    year            INTEGER NOT NULL
    reserve_type_id INTEGER NOT NULL     -- FK to reserve_types.id
    volume_mmboe    REAL    NOT NULL
    PRIMARY KEY (region_id, year, reserve_type_id)

4. reserve_notes  (distractor table – *not* required for the task)
    id INTEGER PRIMARY KEY
    region_id INTEGER
    year INTEGER
    note TEXT

The two-table split (regions / reserve_types) plus the fact that data live in
`reserves` as *foreign-key* IDs makes the retrieval path less direct than the
initial environment.

Additional distractor rows are inserted so that an agent that naïvely chooses
"the first row" is likely to be wrong.
"""

REGIONS: List[str] = [
    "US Onshore",
    "Canada",
    "North America",
    # distractors
    "Europe",
    "Asia Pacific",
]

RESERVE_TYPES: List[str] = [
    "Proved Undeveloped",
    "Proved Developed",
    "Probable",  # distractor
]

# ---------------------------
# Helper functions
# ---------------------------

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Simple wrapper around executemany that keeps the code concise"""
    cur.executemany(sql, rows)


def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ----------------- schema -----------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE regions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE reserve_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE reserves (
            region_id       INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            reserve_type_id INTEGER NOT NULL,
            volume_mmboe    REAL    NOT NULL,
            PRIMARY KEY (region_id, year, reserve_type_id),
            FOREIGN KEY (region_id)       REFERENCES regions(id),
            FOREIGN KEY (reserve_type_id) REFERENCES reserve_types(id)
        );

        CREATE TABLE reserve_notes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER,
            year      INTEGER,
            note      TEXT
        );
        """
    )

    # ----------------- dimension data -----------------
    _exec_many(cur, "INSERT INTO regions (name) VALUES (?)", [(r,) for r in REGIONS])
    _exec_many(cur, "INSERT INTO reserve_types (name) VALUES (?)", [(t,) for t in RESERVE_TYPES])

    # Helper maps id <-> name
    cur.execute("SELECT id, name FROM regions")
    region_id_by_name = {name: _id for _id, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM reserve_types")
    type_id_by_name = {name: _id for _id, name in cur.fetchall()}

    # ----------------- factual rows (needed for answer) -----------------
    essential_rows = [
        # (region, year, reserve_type, volume)
        ("US Onshore", 2010, "Proved Undeveloped", 411.0),
        ("Canada",      2010, "Proved Undeveloped", 420.0),
        ("North America", 2010, "Proved Undeveloped", 831.0),
        # add 2011 as well to replicate original table
        ("US Onshore", 2011, "Proved Undeveloped", 403.0),
        ("Canada",      2011, "Proved Undeveloped", 379.0),
        ("North America", 2011, "Proved Undeveloped", 782.0),
    ]

    # ----------------- distractor rows -----------------
    distractor_rows = [
        ("Europe",        2010, "Proved Undeveloped", 250.0),
        ("Europe",        2010, "Proved Developed",   600.0),
        ("US Onshore",    2010, "Proved Developed",   900.0),
        ("Canada",        2010, "Proved Developed",   800.0),
        ("Asia Pacific",  2011, "Proved Undeveloped", 190.0),
        ("Asia Pacific",  2011, "Proved Developed",   410.0),
        ("North America", 2010, "Proved Developed",  2_300.0),  # big distractor value
    ]

    def _mk(row: Tuple[str, int, str, float]):
        region, year, rtype, vol = row
        return (
            region_id_by_name[region],
            year,
            type_id_by_name[rtype],
            vol,
        )

    all_rows = [_mk(r) for r in essential_rows + distractor_rows]
    _exec_many(
        cur,
        "INSERT INTO reserves (region_id, year, reserve_type_id, volume_mmboe) VALUES (?,?,?,?)",
        all_rows,
    )

    # Notes table – only for realism / noise.
    notes = [
        (region_id_by_name["US Onshore"], 2010, "Conversion activity expected to increase developed reserves next year."),
        (region_id_by_name["Europe"], 2010, "Exploration halted due to regulatory issues."),
        (region_id_by_name["North America"], 2011, "Royalties impact due to higher oil price."),
    ]
    _exec_many(cur, "INSERT INTO reserve_notes (region_id, year, note) VALUES (?,?,?)", notes)

    conn.commit()
    conn.close()


# ---------------------------
# main script entry point
# ---------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite database for PUD reserve scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to store the generated SQLite DB")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
