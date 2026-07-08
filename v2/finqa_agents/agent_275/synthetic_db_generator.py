import argparse
import sqlite3
import os
from datetime import datetime

"""
This script generates a *minimal* synthetic SQLite database that is sufficient to
answer the sample finance-domain question:

    "By what percentage did the Level-3 balance decrease during 2018?"

Only the absolutely necessary data are inserted so that higher-level tool
abstractions (created in later steps) can query the opening and closing Level-3
balances for 2018 and compute the percentage change.

Database: synthetic_finance.db  (unless another path is supplied via --output)

Schema
------
balances
    id          INTEGER PRIMARY KEY
    category    TEXT            -- e.g. "level 3"
    date        TEXT            -- ISO date string, e.g. "2018-01-01"
    balance     REAL            -- monetary balance (millions, thousands – unit irrelevant)

Only two rows are required for this step:
    (level 3, 2018-01-01, 278)
    (level 3, 2018-12-31, 230)

Running the script repeatedly will DROP any existing `balances` table first so
that the contents are deterministic.
"""

def create_connection(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS balances;")
    cur.execute(
        """CREATE TABLE balances (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            balance REAL NOT NULL
        );"""
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = [
        ("level 3", "2018-01-01", 278.0),
        ("level 3", "2018-12-31", 230.0),
    ]
    cur.executemany("INSERT INTO balances (category, date, balance) VALUES (?, ?, ?);", rows)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    # Ensure parent directory exists if a path with folders is supplied
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()