#!/usr/bin/env python
"""
synthetic_db_generator.py

Step 2: Build the minimal synthetic SQLite database that contains the
information required to answer the question:
    "what is the total value of restricted stock units outstanding at
     October 30, 2010?"

The only data the forthcoming tools will need are:
    • the amount of restricted stock units outstanding on 2010-10-30
    • the weighted-average grant-date fair value per share for those units

We therefore create one simple table – `restricted_stock_unit_activity` –
with the relevant row.  Additional complexity (extra tables / irrelevant
rows) will be added later in the *augmented* version of the environment.

Running this script will create (or overwrite) the SQLite database file
specified via `--output` (default: `synthetic_finance.db`).
"""
import argparse
import sqlite3
from pathlib import Path


def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # Drop the table if it already exists (easier for deterministic reruns)
    cur.execute("DROP TABLE IF EXISTS restricted_stock_unit_activity;")

    # Simple schema for the core data we need
    cur.execute(
        """
        CREATE TABLE restricted_stock_unit_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            activity_date TEXT NOT NULL,   -- ISO-8601 date string
            units INTEGER NOT NULL,        -- number of RSUs (positive or negative)
            grant_date_fair_value REAL     -- USD value per RSU (nullable when N/A)
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert the single row that is strictly necessary to compute the answer.
    cur.execute(
        """
        INSERT INTO restricted_stock_unit_activity
            (description, activity_date, units, grant_date_fair_value)
        VALUES (?, ?, ?, ?);
        """,
        (
            "restricted stock units outstanding at october 30 2010",
            "2010-10-30",
            1265,
            28.21,
        ),
    )

    # (Optional) Insert a few irrelevant rows that are *not* needed for the
    # basic environment but might be useful when someone inspects the DB.
    cur.executemany(
        """
        INSERT INTO restricted_stock_unit_activity
            (description, activity_date, units, grant_date_fair_value)
        VALUES (?, ?, ?, ?);
        """,
        [
            (
                "restricted stock units outstanding at october 31 2009",
                "2009-10-31",
                135,
                22.19,
            ),
            ("units granted during fiscal 2010", "2010-10-30", 1171, 28.86),
            ("restrictions lapsed during fiscal 2010", "2010-10-30", -19, 24.70),
            ("units forfeited during fiscal 2010", "2010-10-30", -22, 29.10),
        ],
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database for RSU question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
