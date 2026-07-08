"""synthetic_db_generator_augmented.py
---------------------------------------------------------------------
Augmented synthetic-database generator for the Fleet Composition task.
Compared with the base version, this script creates a **richer, more
normalized schema** and injects plenty of extra – but ultimately
irrelevant – data.  The important facts that lead to the correct answer
(the number of residential, commercial and industrial vehicles on
2014-12-31) are still present, yet now they are hidden among additional
dates, entities and tables.

Schema (SQLite)
===============
1. business_lines
        id                  INTEGER  PRIMARY KEY AUTOINCREMENT
        name                TEXT     UNIQUE NOT NULL      -- "residential", ...
        high_level_segment  TEXT                         -- e.g. "collection"

2. fleet_counts
        business_line_id    INTEGER  NOT NULL  REFERENCES business_lines(id)
        reporting_date      TEXT     NOT NULL  -- ISO date string
        vehicle_count       INTEGER  NOT NULL
        PRIMARY KEY (business_line_id, reporting_date)

3. fleet_average_age  (not needed for the answer, but present – may mislead)
        business_line_id    INTEGER  NOT NULL  REFERENCES business_lines(id)
        reporting_date      TEXT     NOT NULL
        avg_age_years       REAL     NOT NULL
        PRIMARY KEY (business_line_id, reporting_date)

4. maintenance_programs (completely irrelevant noise for this question)
        id                  INTEGER PRIMARY KEY AUTOINCREMENT
        business_line_id    INTEGER  NOT NULL  REFERENCES business_lines(id)
        program_name        TEXT     NOT NULL
        percent_implemented REAL     NOT NULL   -- 0..100
        last_audit_date     TEXT

Only *fleet_counts* for the 2014-12-31 reporting_date matter for the final
percentage calculation:
    residential : 7600
    commercial  : 4300
    industrial  : 3900
Total fleet size on that date is therefore 15 800 and the residential share
is 48.1 %.

The script wipes any existing database at the requested path and writes the
new one.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from datetime import date, timedelta
from random import randint, uniform, seed

# To make the synthetic data reproducible, fix the RNG seed.
seed(42)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _execute_many(conn: sqlite3.Connection, sql: str, rows: list[tuple]):
    """Light wrapper around `executemany` that auto-commits."""
    cur = conn.cursor()
    cur.executemany(sql, rows)
    conn.commit()


# ---------------------------------------------------------------------------
# Database creator
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str = "synthetic_finance.db") -> None:
    # Start fresh every time to ensure idempotency.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    # --------------------------------------------------
    # 1. business_lines
    # --------------------------------------------------
    conn.execute(
        """
        CREATE TABLE business_lines (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            name               TEXT UNIQUE NOT NULL,
            high_level_segment TEXT
        )
        """
    )

    business_line_rows = [
        ("residential", "collection"),
        ("commercial", "collection"),
        ("industrial", "collection"),
        # Add some decoy segments
        ("recycling", "processing"),
        ("hazardous", "specialty"),
    ]
    _execute_many(
        conn,
        "INSERT INTO business_lines (name, high_level_segment) VALUES (?, ?)",
        business_line_rows,
    )

    # Map names -> generated integer IDs to ease later inserts.
    cur = conn.execute("SELECT id, name FROM business_lines")
    id_lookup = {name: bid for bid, name in cur.fetchall()}

    # --------------------------------------------------
    # 2. fleet_counts  (core table for the answer)
    # --------------------------------------------------
    conn.execute(
        """
        CREATE TABLE fleet_counts (
            business_line_id INTEGER NOT NULL REFERENCES business_lines(id),
            reporting_date   TEXT    NOT NULL,
            vehicle_count    INTEGER NOT NULL,
            PRIMARY KEY (business_line_id, reporting_date)
        )
        """
    )

    # Generate a handful of reporting dates: year-ends from 2012 to 2016 plus
    # an extra mid-year date that could trick an agent.
    reporting_dates = [
        "2012-12-31",
        "2013-12-31",
        "2014-06-30",  # decoy mid-year snapshot
        "2014-12-31",  # <–– this date contains the critical numbers
        "2015-12-31",
        "2016-12-31",
    ]

    fleet_count_rows: list[tuple] = []
    for bname in id_lookup:
        for rdate in reporting_dates:
            # If we are at the crucial 2014-12-31, plug in the true values for
            # the three relevant lines.  Everything else is random noise.
            if rdate == "2014-12-31" and bname in ("residential", "commercial", "industrial"):
                if bname == "residential":
                    count = 7600
                elif bname == "commercial":
                    count = 4300
                else:  # industrial
                    count = 3900
            else:
                # Generate plausible yet irrelevant values.
                base = {
                    "residential": 7000,
                    "commercial": 4000,
                    "industrial": 3800,
                    "recycling": 1200,
                    "hazardous": 600,
                }[bname]
                # Add random ±10 % variation by year/date.
                variation = base * uniform(-0.1, 0.1)
                count = int(base + variation)
            fleet_count_rows.append((id_lookup[bname], rdate, count))

    _execute_many(
        conn,
        "INSERT INTO fleet_counts (business_line_id, reporting_date, vehicle_count) VALUES (?, ?, ?)",
        fleet_count_rows,
    )

    # --------------------------------------------------
    # 3. fleet_average_age  (decoy – not required for final answer)
    # --------------------------------------------------
    conn.execute(
        """
        CREATE TABLE fleet_average_age (
            business_line_id INTEGER NOT NULL REFERENCES business_lines(id),
            reporting_date   TEXT    NOT NULL,
            avg_age_years    REAL    NOT NULL,
            PRIMARY KEY (business_line_id, reporting_date)
        )
        """
    )

    avg_age_rows: list[tuple] = []
    for bname in id_lookup:
        for rdate in reporting_dates:
            # Use the age numbers from 2014-12-31 that were disclosed in the
            # source document; everything else is again random.
            if rdate == "2014-12-31" and bname in ("residential", "commercial"):
                age = 7.0
            elif rdate == "2014-12-31" and bname == "industrial":
                age = 9.0
            else:
                age = round(uniform(5.5, 10.5), 1)
            avg_age_rows.append((id_lookup[bname], rdate, age))

    _execute_many(
        conn,
        "INSERT INTO fleet_average_age (business_line_id, reporting_date, avg_age_years) VALUES (?, ?, ?)",
        avg_age_rows,
    )

    # --------------------------------------------------
    # 4. maintenance_programs  (pure noise)
    # --------------------------------------------------
    conn.execute(
        """
        CREATE TABLE maintenance_programs (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            business_line_id  INTEGER NOT NULL REFERENCES business_lines(id),
            program_name      TEXT    NOT NULL,
            percent_implemented REAL  NOT NULL,
            last_audit_date   TEXT
        )
        """
    )

    mp_rows = []
    for bname in id_lookup:
        mp_rows.append(
            (
                id_lookup[bname],
                f"StdMaint_{bname}",
                round(uniform(30.0, 95.0), 1),
                str(date(2015, randint(1, 12), randint(1, 28))),
            )
        )
    _execute_many(
        conn,
        "INSERT INTO maintenance_programs (business_line_id, program_name, percent_implemented, last_audit_date) VALUES (?, ?, ?, ?)",
        mp_rows,
    )

    # Finalize
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Create an augmented synthetic fleet database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
