"""
synthetic_db_generator_augmented.py
----------------------------------
Builds an *augmented* version of the synthetic database for the finance
scenario.  Compared with the minimal DB, this version introduces a more
realistic, multi-table schema, temporal data and a handful of distracting
extra records so that the answer (percentage of doors located in the
United States and Canada) is still retrievable but requires a longer,
less direct path.

Schema
======
1. regions
   - id              INTEGER  PRIMARY KEY AUTOINCREMENT
   - canonical_name  TEXT     UNIQUE NOT NULL         -- e.g. "United States and Canada"
   - parent_id       INTEGER  REFERENCES regions(id)  -- allows hierarchical regions (noise)

2. region_aliases
   - id         INTEGER PRIMARY KEY AUTOINCREMENT
   - region_id  INTEGER NOT NULL  REFERENCES regions(id)
   - alias      TEXT    NOT NULL                     -- e.g. "North America"

3. metrics
   - id           INTEGER PRIMARY KEY AUTOINCREMENT
   - region_id    INTEGER NOT NULL  REFERENCES regions(id)
   - metric_name  TEXT    NOT NULL                  -- e.g. "door_count"
   - metric_value REAL    NOT NULL
   - as_of_date   TEXT    NOT NULL  (ISO date)

Only the *latest* metric row for each (region, metric_name) should be
used when answering the question, but older rows are included to add
noise.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper routines
# ---------------------------------------------------------------------------

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Execute *sql* for each row in *rows*.  Saves a few lines."""
    cur.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Main DB builder
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str = "synthetic_finance.db") -> None:
    """Create / overwrite an SQLite DB with the augmented schema & data."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE regions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT UNIQUE NOT NULL,
            parent_id      INTEGER,
            FOREIGN KEY (parent_id) REFERENCES regions(id)
        );

        CREATE TABLE region_aliases (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL REFERENCES regions(id),
            alias     TEXT NOT NULL
        );

        CREATE TABLE metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id    INTEGER NOT NULL REFERENCES regions(id),
            metric_name  TEXT    NOT NULL,
            metric_value REAL    NOT NULL,
            as_of_date   TEXT    NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2. Populate *regions*
    # ---------------------------------------------------------------------
    regions = [
        ("United States and Canada", None),  # id 1
        ("Europe", None),                     # id 2
        ("Asia", None),                       # id 3
        ("Global Total", None),               # id 4 – our "total"
        # noise regions
        ("Latin America", None),             # id 5
        ("Middle East", None),               # id 6
    ]
    _exec_many(cur, "INSERT INTO regions (canonical_name, parent_id) VALUES (?, ?);", regions)

    # Map canonical name to region_id for convenience
    cur.execute("SELECT id, canonical_name FROM regions")
    region_id_map = {name: _id for _id, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 3. Populate *region_aliases* (adds alternative naming noise)
    # ---------------------------------------------------------------------
    aliases = [
        (region_id_map["United States and Canada"], "US & Canada"),
        (region_id_map["United States and Canada"], "North America"),  # misleading alias
        (region_id_map["Global Total"], "Total"),
        (region_id_map["Global Total"], "Worldwide"),
    ]
    _exec_many(cur, "INSERT INTO region_aliases (region_id, alias) VALUES (?, ?);", aliases)

    # ---------------------------------------------------------------------
    # 4. Populate *metrics*
    # ---------------------------------------------------------------------
    today = _dt.date.today().isoformat()  # irrelevant current date used for other metrics

    metric_rows: List[Tuple] = []

    # Authoritative snapshot – the one we want the agent to ultimately use
    snapshot_date = "2011-04-02"
    metric_rows.extend(
        [
            (region_id_map["United States and Canada"], "door_count", 5943, snapshot_date),
            (region_id_map["Europe"], "door_count", 3919, snapshot_date),
            (region_id_map["Asia"], "door_count", 93, snapshot_date),
            (region_id_map["Global Total"], "door_count", 9955, snapshot_date),
        ]
    )

    # Older historical noise – slightly different numbers
    historic_date = "2010-12-31"
    metric_rows.extend(
        [
            (region_id_map["United States and Canada"], "door_count", 5800, historic_date),
            (region_id_map["Europe"], "door_count", 3900, historic_date),
            (region_id_map["Asia"], "door_count", 90, historic_date),
            (region_id_map["Global Total"], "door_count", 9790, historic_date),
        ]
    )

    # Completely irrelevant metric noise – different metric_name
    metric_rows.extend(
        [
            (region_id_map["Latin America"], "revenue", 123.4, today),
            (region_id_map["Middle East"], "door_count", 47, today),  # noise new region
        ]
    )

    _exec_many(
        cur,
        """INSERT INTO metrics (region_id, metric_name, metric_value, as_of_date)
           VALUES (?, ?, ?, ?);""",
        metric_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database successfully written to {args.output}")


if __name__ == "__main__":
    main()
