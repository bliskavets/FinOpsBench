import argparse
import sqlite3
import os

"""
This script builds a *minimal* synthetic finance SQLite database that is
sufficient to answer the current question about cigarette shipment
volumes.  In the initial version we purposefully keep the schema tiny –
only the entities required for a correct solution are created.  More
elaborate schemas and distracting data will be added later in the
augmented generator.

Schema
------
1. shipments
   - id              INTEGER PRIMARY KEY
   - product         TEXT            (e.g. "cigarettes")
   - year            INTEGER         (calendar year)
   - volume_billion  REAL            (shipment volume in billions)

2. percent_changes
   - id              INTEGER PRIMARY KEY
   - product         TEXT            (same domain as shipments.product)
   - year            INTEGER         (the year whose change vs. prior year is recorded)
   - pct_change      REAL            (signed percentage – negative for a decrease)

Rows that are strictly needed for the solution:
  shipments        -> 2016 cigarettes … 122.9
  percent_changes  -> 2016 cigarettes … -2.5
"""

def build_database(db_path: str):
    # Delete existing file to make the script idempotent when re-run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create tables
    cur.executescript(
        """
        CREATE TABLE shipments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            year INTEGER NOT NULL,
            volume_billion REAL NOT NULL
        );

        CREATE TABLE percent_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            year INTEGER NOT NULL,
            pct_change REAL NOT NULL
        );
        """
    )

    # 2. Insert *only* the rows that are indispensable for the task
    cur.execute(
        "INSERT INTO shipments (product, year, volume_billion) VALUES (?,?,?);",
        ("cigarettes", 2016, 122.9),
    )

    cur.execute(
        "INSERT INTO percent_changes (product, year, pct_change) VALUES (?,?,?);",
        ("cigarettes", 2016, -2.5),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
