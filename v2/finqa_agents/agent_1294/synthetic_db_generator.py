import argparse
import os
import sqlite3

# Synthetic database generator for the "average ending balance of OCI" task
# This script creates a SQLite database and populates it with just enough
# data to compute the correct answer.


def create_schema(conn: sqlite3.Connection):
    """Create tables required for the task."""
    cur = conn.cursor()

    # One simple table that keeps yearly beginning and ending balances of the
    # gross unrecognised tax benefits (in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_benefit_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE,
            beginning_balance REAL,
            ending_balance REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that are necessary for the question."""
    cur = conn.cursor()

    # Values copied from the provided markdown table (in millions)
    data = [
        (2010, 971.0, 943.0),
        (2009, 506.0, 971.0),
        (2008, 475.0, 506.0),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO tax_benefit_balances (year, beginning_balance, ending_balance)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the OCI task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB should be written")
    args = parser.parse_args()

    # Delete old db if present to avoid stale schema/data issues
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