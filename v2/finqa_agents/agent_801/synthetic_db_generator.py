import argparse
import sqlite3
import os
from datetime import date

"""
Synthetic DB Generator for facilities square footage information.
The database is minimal for now, containing only the data needed to
answer the question:
    "As of December 31, 2015 what was the ratio of the square footage in
     Alpharetta Georgia to Jersey City New Jersey?"

Schema
------
Table: facilities
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    location        TEXT            -- e.g. "alpharetta georgia"
    square_footage  INTEGER         -- net square footage
    as_of_date      TEXT            -- ISO date string, e.g. "2015-12-31"

The generator populates the table with several significant facilities as
mentioned in the scenario to avoid the answer being trivially discoverable
by probing for just two rows.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            square_footage INTEGER NOT NULL,
            as_of_date TEXT NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the relevant records plus a few distractors."""
    rows = [
        ("alpharetta georgia", 260000, "2015-12-31"),
        ("jersey city new jersey", 109000, "2015-12-31"),
        ("arlington virginia", 102000, "2015-12-31"),
        ("sandy utah", 66000, "2015-12-31"),
        ("menlo park california", 63000, "2015-12-31"),
        ("new york new york", 52000, "2015-12-31"),
        # Extra rows for other dates to provide additional (non-answer) data.
        ("alpharetta georgia", 255000, "2014-12-31"),
        ("jersey city new jersey", 110000, "2014-12-31"),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO facilities (location, square_footage, as_of_date) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def generate_database(db_path: str):
    # Remove existing file to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite database file",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
