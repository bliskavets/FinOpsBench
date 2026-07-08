import argparse
import os
import sqlite3

"""
This script creates a *minimal* SQLite database that is sufficient to answer the
question: "in data what was the average cash conversion cycle for the three year
period?"  

The database contains a single table `cash_conversion_cycle` that stores the cash
conversion-cycle metric (in days) for each calendar year in the three-year
period.  

Schema
======
cash_conversion_cycle(
    year        INTEGER PRIMARY KEY, -- e.g. 2015
    cycle_days  REAL                -- e.g. 21.0
)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_conversion_cycle (
            year INTEGER PRIMARY KEY,
            cycle_days REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the three required rows for years 2015-2017."""
    data = [
        (2015, 21.0),
        (2016, 19.0),
        (2017, 19.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO cash_conversion_cycle (year, cycle_days) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Remove an existing DB at the same path to guarantee idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
