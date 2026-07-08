"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer / harder SQLite database than the minimal version produced in
`synthetic_db_generator.py`.  The main differences are:

1. A proper relational schema is used – business segments live in their own
   table and are referenced via foreign-keys.
2. The `floor_space` numbers are recorded per **year** so the agent must filter
   for the correct reporting date (2010) instead of relying on a single row.
3. Additional years (2009, 2011) and a few irrelevant segments are injected to
   increase the amount of potentially distracting information.

Schema
======
business_segment
    id      INTEGER  PRIMARY KEY
    name    TEXT     UNIQUE NOT NULL

floor_space
    id                  INTEGER PRIMARY KEY
    segment_id          INTEGER  REFERENCES business_segment(id)
    fiscal_year         INTEGER  -- e.g. 2010
    owned               REAL     -- million sq-ft
    leased              REAL
    government_owned    REAL
    total               REAL

Only the data for fiscal-year 2010 and the five *relevant* segments retains the
true values from the 10-K excerpt; everything else is noise.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from random import uniform
from typing import Dict, List, Tuple

###############################################################################
# Constants & Helpers
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# True numbers for 2010 pulled from the original table
TRUE_2010_DATA: Dict[str, Tuple[float, float, float, float]] = {
    "aeronautics": (5.2, 3.7, 15.2, 24.1),
    "electronic systems": (10.3, 11.5, 7.1, 28.9),
    "information systems & global solutions": (2.6, 7.9, 0.0, 10.5),  # typo fixed to 0.0
    "space systems": (8.6, 1.6, 0.9, 11.1),
    "corporate activities": (2.9, 0.8, 0.0, 3.7),
}

# Extra business segments that are NOT relevant to the question.  They either
# have zero totals for 2010 or appear only in other fiscal years.
DISTRACTOR_SEGMENTS: List[str] = [
    "legacy operations",
    "health systems",
    "energy solutions",
]

ALL_SEGMENTS: List[str] = list(TRUE_2010_DATA.keys()) + DISTRACTOR_SEGMENTS

YEARS: List[int] = [2009, 2010, 2011]  # three fiscal years in the DB

###############################################################################
# Database builder
###############################################################################

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create the two-table relational schema."""
    cur.executescript(
        """
        CREATE TABLE business_segment (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE floor_space (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id          INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            owned               REAL,
            leased              REAL,
            government_owned    REAL,
            total               REAL,
            FOREIGN KEY (segment_id) REFERENCES business_segment(id)
        );
        """
    )


def insert_segments(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert all business segments and return a mapping from name -> id."""
    cur.executemany(
        "INSERT INTO business_segment(name) VALUES (?)",
        [(name,) for name in ALL_SEGMENTS],
    )
    cur.execute("SELECT id, name FROM business_segment")
    return {name: seg_id for seg_id, name in cur.fetchall()}


def generate_random_row(baseline_total: float | None = None) -> Tuple[float, float, float, float]:
    """Create a *plausible but fake* (owned, leased, gov_owned, total) tuple.

    If `baseline_total` is provided, values will be jittered around it;
    otherwise a random base between 5 and 30 is selected.
    """
    if baseline_total is None:
        baseline_total = uniform(5.0, 30.0)
    owned = baseline_total * uniform(0.3, 0.5)
    leased = baseline_total * uniform(0.2, 0.4)
    gov_owned = baseline_total - owned - leased
    total = owned + leased + gov_owned  # should equal baseline_total
    # Round to one decimal place for consistency with the 10-K style
    return tuple(round(x, 1) for x in (owned, leased, gov_owned, total))  # type: ignore


def populate_floor_space(cur: sqlite3.Cursor, seg_id_map: Dict[str, int]) -> None:
    """Load floor_space rows for 2009-2011, embedding the *true* 2010 data."""

    rows: List[Tuple[int, int, float, float, float, float]] = []

    # 1) Insert TRUE data for 2010
    for seg_name, metrics in TRUE_2010_DATA.items():
        seg_id = seg_id_map[seg_name]
        owned, leased, gov, total = metrics
        rows.append((seg_id, 2010, owned, leased, gov, total))

    # 2) Generate random data for other years / segments (noise)
    for year in YEARS:
        if year == 2010:
            # For the true segments we already inserted the real records.
            # For distractor segments we either insert zeros (for 2010) or random data.
            for seg_name in DISTRACTOR_SEGMENTS:
                seg_id = seg_id_map[seg_name]
                owned, leased, gov, total = (0.0, 0.0, 0.0, 0.0)  # irrelevant for 2010
                rows.append((seg_id, 2010, owned, leased, gov, total))
            continue

        # For 2009 and 2011, create random rows for *all* segments (including real ones)
        for seg_name in ALL_SEGMENTS:
            seg_id = seg_id_map[seg_name]
            owned, leased, gov, total = generate_random_row()
            rows.append((seg_id, year, owned, leased, gov, total))

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO floor_space (
            segment_id, fiscal_year, owned, leased, government_owned, total
        ) VALUES (?,?,?,?,?,?)
        """,
        rows,
    )

###############################################################################
# Entrypoint
###############################################################################

def build_database(db_path: str = DB_DEFAULT_PATH) -> None:
    """Create (or replace) the SQLite database at `db_path`."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seg_id_map = insert_segments(cur)
    populate_floor_space(cur, seg_id_map)

    conn.commit()
    conn.close()


def cli():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    cli()
