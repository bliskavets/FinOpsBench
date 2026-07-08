import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
This script builds a more complex SQLite schema than the minimal
synthetic_db_generator.py.  The *information required to answer the
question is still present* but is now spread across multiple linked
tables, with plenty of distractors to increase the environment’s
complexity.

Schema Overview
---------------
1. assets
   - asset_id       INTEGER  PK
   - canonical_name TEXT     UNIQUE

2. asset_aliases   (many aliases can map to the same asset)
   - alias          TEXT     PK
   - asset_id       INTEGER  FK → assets(asset_id)

3. reporting_periods
   - period_id      INTEGER  PK
   - fiscal_year    INTEGER  (e.g. 2008)
   - period_label   TEXT      (e.g. "december 31 2008")

4. asset_reports   (fact table)
   - asset_id       INTEGER  FK → assets(asset_id)
   - period_id      INTEGER  FK → reporting_periods(period_id)
   - amount         REAL      (in billions of dollars)
   PRIMARY KEY(asset_id, period_id)

The numbers relevant to the question:
   available-for-sale securities @ 2007 year-end = 0.2
   available-for-sale securities @ 2008 year-end = 0.1
All other rows are noise / distractors.
"""

###############################################################################
# Utility helpers                                                             #
###############################################################################


def _maybe_remove_old(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)


def _execute_many(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(sql, rows)
    conn.commit()


###############################################################################
# Core builder                                                                #
###############################################################################


def create_augmented_database(db_path: str):
    _maybe_remove_old(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE assets (
            asset_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE asset_aliases (
            alias     TEXT PRIMARY KEY,
            asset_id  INTEGER NOT NULL,
            FOREIGN KEY(asset_id) REFERENCES assets(asset_id)
        );

        CREATE TABLE reporting_periods (
            period_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year   INTEGER NOT NULL,
            period_label  TEXT NOT NULL
        );

        CREATE TABLE asset_reports (
            asset_id   INTEGER NOT NULL,
            period_id  INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            PRIMARY KEY(asset_id, period_id),
            FOREIGN KEY(asset_id)   REFERENCES assets(asset_id),
            FOREIGN KEY(period_id)  REFERENCES reporting_periods(period_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    assets = [
        "available-for-sale securities",
        "cash",
        "loans",
        "long-term debt",
        "other liabilities",
        # extra distracting asset types
        "trading assets",
        "derivatives",
        "goodwill",
        "equity investments",
    ]
    _execute_many(
        conn,
        "INSERT INTO assets (canonical_name) VALUES (?)",
        [(name,) for name in assets],
    )

    # Fetch IDs to build FK rows easily
    cur.execute("SELECT asset_id, canonical_name FROM assets")
    id_map = {name: aid for aid, name in cur.fetchall()}

    # Aliases (at least one per asset, plus some extras for confusion)
    alias_rows = []
    for name in assets:
        alias_rows.append((name, id_map[name]))  # exact match alias

    # Add a handful of alternative aliases for the key asset & others
    alias_rows.extend(
        [
            ("AFS", id_map["available-for-sale securities"]),
            ("available for sale securities", id_map["available-for-sale securities"]),
            ("cash & cash equivalents", id_map["cash"]),
            ("customer loans", id_map["loans"]),
        ]
    )
    _execute_many(conn, "INSERT INTO asset_aliases (alias, asset_id) VALUES (?, ?)", alias_rows)

    # Reporting periods — year-end for 2006-2009 plus some quarterly labels
    period_rows = []
    for year in range(2006, 2010):
        period_rows.append((year, f"december 31 {year}"))
    # add some quarters to distract
    for year in range(2007, 2009):
        for q, label in enumerate(["march 31", "june 30", "september 30"], start=1):
            period_rows.append((year, f"{label} {year}"))

    _execute_many(
        conn,
        "INSERT INTO reporting_periods (fiscal_year, period_label) VALUES (?, ?)",
        period_rows,
    )

    # query back period_id map for quick reference
    cur.execute("SELECT period_id, fiscal_year, period_label FROM reporting_periods")
    period_map = {
        (row[1], row[2]): row[0] for row in cur.fetchall()
    }  # key = (year,label)

    # ------------------------------------------------------------------
    # Populate fact table (asset_reports)
    # ------------------------------------------------------------------
    report_rows: List[Tuple[int, int, float]] = []

    rng = random.Random(42)

    def random_amount(low=0.05, high=15.0):
        return round(rng.uniform(low, high), 1)

    # First, insert the *critical* two rows with correct values
    key_asset_id = id_map["available-for-sale securities"]
    report_rows.append((key_asset_id, period_map[(2007, "december 31 2007")], 0.2))
    report_rows.append((key_asset_id, period_map[(2008, "december 31 2008")], 0.1))

    # Fill remaining combinations with random amounts (noise)
    for asset_name, asset_id in id_map.items():
        for year in range(2006, 2010):
            period_key = (year, f"december 31 {year}")
            pid = period_map[period_key]
            # Skip the two values we already inserted
            if asset_id == key_asset_id and year in (2007, 2008):
                continue
            report_rows.append((asset_id, pid, random_amount()))

    # Add quarterly noise data as well
    for asset_id in id_map.values():
        for year in (2007, 2008):
            for label in ("march 31", "june 30", "september 30"):
                pid = period_map[(year, f"{label} {year}")]
                report_rows.append((asset_id, pid, random_amount()))

    _execute_many(
        conn,
        "INSERT INTO asset_reports (asset_id, period_id, amount) VALUES (?, ?, ?)",
        report_rows,
    )

    conn.close()


###############################################################################
# Command-line entrypoint                                                     #
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
