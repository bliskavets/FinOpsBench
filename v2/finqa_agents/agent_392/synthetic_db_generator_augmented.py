import argparse
import os
import sqlite3
from typing import List, Tuple, Dict

"""
Synthetic DB Generator (Augmented)
---------------------------------
This script builds a *richer* SQLite database than the one created in
`synthetic_db_generator.py`.  The goal of the augmented version is to:
  • introduce a small relational schema instead of a single flat table;
  • add additional – sometimes misleading – data that is **not** needed to
    answer the target question but that will force an agent to reason; and
  • keep the critical rows intact so that the correct answer (3936) remains
    derivable.

Schema (augmented):
    regions(
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        name         TEXT UNIQUE NOT NULL,
        continent    TEXT NOT NULL,
        is_summary   INTEGER NOT NULL DEFAULT 0   -- 1 means the row is an intra-continent summary
    )

    net_undeveloped_acreage(
        region_id     INTEGER NOT NULL REFERENCES regions(id),
        year          INTEGER NOT NULL,
        acres_k       INTEGER NOT NULL,
        UNIQUE(region_id, year)
    )

    region_aliases(   -- extra indirection / noise
        alias        TEXT PRIMARY KEY,
        region_id    INTEGER NOT NULL REFERENCES regions(id)
    )

Notes on additional noise:
  • Several *other* “Africa” regions ("north africa", "southern africa", …)
    are inserted so that naïve logic that blindly aggregates every row whose
    name contains the word "africa" will produce the wrong answer.
  • 2015 values for those noise regions are chosen so that they *do not* alter
    the real answer (3936) if they are ignored, but will inflate the sum if
    an agent includes them.
  • Alias rows (e.g. "africa total", "africa other") point back to the real
    regions – an agent might need an extra step to resolve them if it chooses
    to follow aliases instead of the canonical names.
"""

######################################################################
# Helper functions to prepare the synthetic data                     #
######################################################################

def _core_region_rows() -> List[Tuple[str, str, int]]:
    """Return (name, continent, is_summary) rows **required** to answer Q."""
    return [
        ("other africa", "Africa", 0),
        ("total africa", "Africa", 1),  # Marked as summary just for variety
        # Keep a few non-African regions found in the original table
        ("u.s.", "North America", 0),
        ("e.g.", "Africa", 0),  # Equatorial Guinea (noise but from orig. table)
        ("other international", "Various", 0),
    ]


def _noise_region_rows() -> List[Tuple[str, str, int]]:
    """Return extra regions to make reasoning harder."""
    return [
        ("north africa", "Africa", 0),
        ("southern africa", "Africa", 0),
        ("west africa", "Africa", 0),
        ("east africa", "Africa", 0),
        ("central africa", "Africa", 0),
        ("total europe", "Europe", 1),
        ("other europe", "Europe", 0),
    ]


def _yearly_rows() -> List[Tuple[str, int, int]]:
    """Return (region_name, year, acres_k) for ALL regions we want."""
    base = []
    # Numbers from the original table (answer-relevant rows first)
    for region, value2015, value2016, value2017 in [
        ("other africa", 1950, 1502, 1089),
        ("total africa", 1986, 1502, 1089),
        ("u.s.", 211, 150, 94),
        ("e.g.", 36, 2014, 2014),
        ("other international", 88, 2014, 2014),
    ]:
        base.extend([
            (region, 2015, value2015),
            (region, 2016, value2016),
            (region, 2017, value2017),
        ])

    # Now fabricate noisy data for the synthetic Africa sub-regions.
    # Values are chosen to *not* sum to 3936 (to punish unconditional sums).
    for region in [
        "north africa",
        "southern africa",
        "west africa",
        "east africa",
        "central africa",
    ]:
        base.extend([
            (region, 2015, 123),   # arbitrary but non-zero
            (region, 2016, 456),
            (region, 2017, 789),
        ])

    # Europe noise (irrelevant to the question)
    for region in ["total europe", "other europe"]:
        base.extend([
            (region, 2015, 321),
            (region, 2016, 654),
            (region, 2017, 987),
        ])

    return base


def _alias_rows(region_name_to_id: Dict[str, int]) -> List[Tuple[str, int]]:
    """Return some aliases pointing to existing region IDs."""
    pairs = [
        ("africa other", "other africa"),
        ("africa total", "total africa"),
        ("us", "u.s."),
    ]
    return [(alias, region_name_to_id[target]) for alias, target in pairs]

######################################################################
# DB Builder                                                         #
######################################################################

def _init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS regions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            continent   TEXT NOT NULL,
            is_summary  INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS net_undeveloped_acreage (
            region_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            acres_k     INTEGER NOT NULL,
            UNIQUE(region_id, year),
            FOREIGN KEY(region_id) REFERENCES regions(id)
        );

        CREATE TABLE IF NOT EXISTS region_aliases (
            alias       TEXT PRIMARY KEY,
            region_id   INTEGER NOT NULL,
            FOREIGN KEY(region_id) REFERENCES regions(id)
        );
        """
    )
    conn.commit()


def _populate(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Insert regions and collect their IDs.
    region_rows = _core_region_rows() + _noise_region_rows()
    cur.executemany("INSERT INTO regions(name, continent, is_summary) VALUES(?,?,?);", region_rows)

    # Map region name -> id
    cur.execute("SELECT id, name FROM regions;")
    name_to_id: Dict[str, int] = {name: rid for rid, name in cur.fetchall()}

    # 2. Insert acreage rows.
    acreage_rows = _yearly_rows()
    cur.executemany(
        "INSERT OR IGNORE INTO net_undeveloped_acreage(region_id, year, acres_k) VALUES (?,?,?);",
        [(name_to_id[r], y, v) for r, y, v in acreage_rows],
    )

    # 3. Insert aliases for some regions.
    alias_rows = _alias_rows(name_to_id)
    cur.executemany("INSERT OR IGNORE INTO region_aliases(alias, region_id) VALUES(?,?);", alias_rows)

    conn.commit()


def build_augmented_db(db_path: str):
    # Delete any pre-existing database with the same name to start fresh.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        _init_schema(conn)
        _populate(conn)
    finally:
        conn.close()


######################################################################
# Entry-point                                                       #
######################################################################

def main():
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to write the sqlite database")
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
