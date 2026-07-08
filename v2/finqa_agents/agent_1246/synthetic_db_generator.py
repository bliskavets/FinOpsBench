import argparse
import os
import sqlite3

"""
Synthetic Database Generator
---------------------------
This script creates a small SQLite database that captures the minimum amount of
information required to compute the percentage change in the company's total
debt between 2014 and 2015.

Schema (initial / non-augmented version)
=======================================
Table: debt_summary
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    fiscal_year INTEGER                 -- e.g., 2014, 2015
    line_item   TEXT NOT NULL           -- e.g., "total debt"
    amount_mil  REAL NOT NULL           -- amount expressed in millions

Only the rows relevant to the question are inserted, although more could be
added later in the augmented generator.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_mil REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    """Insert only the data needed to answer the question."""
    data_rows = [
        # (fiscal_year, line_item, amount_mil)
        (2014, "total debt", 5582.0),
        (2015, "total debt", 5737.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO debt_summary (fiscal_year, line_item, amount_mil) VALUES (?,?,?);",
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    # Remove existing DB if any (to avoid conflicts when script is re-run)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
