import argparse
import os
import sqlite3

"""
Synthetic Database Generator
---------------------------
Creates a minimal SQLite database that contains the information
needed to answer the sample question:
    "in 2004 what was the net change in cash"
The net change in cash is defined as the sum of the three major cash
flow components (operating, investing, financing) for a given year.
The database therefore contains a single table `cash_flows` with the
following schema:
    cash_flows(
        year INTEGER,
        category TEXT,         -- one of 'operating', 'investing', 'financing'
        amount  INTEGER        -- signed amount, in millions of USD
    )
Rows for 2002-2004 are inserted; only the 2004 rows are strictly
necessary, but adding the neighbouring years makes the structure a
little more realistic while still simple for the initial stage.
"""

CASH_FLOW_DATA = [
    # year, category, amount (USD millions; investing is negative by convention)
    (2004, 'operating',  2634),
    (2004, 'investing', -2401),
    (2004, 'financing',  477),

    (2003, 'operating',  3896),
    (2003, 'investing', -8387),
    (2003, 'financing',  4608),

    (2002, 'operating',  2577),
    (2002, 'investing', -6600),
    (2002, 'financing',  4037),
]


def build_database(db_path: str):
    # Remove existing database to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE cash_flows (
            year     INTEGER NOT NULL,
            category TEXT    NOT NULL,
            amount   INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )

    # Insert data
    cur.executemany(
        "INSERT INTO cash_flows (year, category, amount) VALUES (?, ?, ?);",
        CASH_FLOW_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
