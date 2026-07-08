import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database sufficient to answer the question:
"What was the percentage increase in the contingent rent expense from 2010 to 2011?"

Schema
------
lease_expenses
    year                INTEGER
    category            TEXT      -- e.g., 'contingent_rent'
    amount_millions     REAL      -- amount expressed in millions of dollars

Only the rows strictly necessary for the computation are inserted, in order to
keep the initial environment simple. Rows for 2009-2011 are provided so the
agent can, if needed, verify context beyond the two target years.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_expenses (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    data = [
        (2009, 'contingent_rent', 0.6),
        (2010, 'contingent_rent', 2.0),
        (2011, 'contingent_rent', 3.6),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO lease_expenses (year, category, amount_millions) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    if os.path.dirname(args.output):
        os.makedirs(os.path.dirname(args.output), exist_ok=True)

    # (Re)create the database
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()