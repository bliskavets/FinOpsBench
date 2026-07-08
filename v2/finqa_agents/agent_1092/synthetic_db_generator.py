import argparse
import sqlite3
import os

"""
This script builds a **minimal** sqlite database that contains the information
necessary to answer the question:
    "What was the change in asset retirement obligations between 2002 and 2003?"

The schema purposefully focuses on data that will be accessed through higher-level
abstractions (tools) in the following steps.  We create a single table that
tracks the year-end balance of the Asset Retirement Obligation (ARO) liability
in millions of US dollars.

Table: aro_balances
    year              INTEGER  PRIMARY KEY
    balance_million   REAL     -- balance at 31 December of the year, in millions USD

Rows inserted (values in millions):
    2001 : 23
    2002 : 15
    2003 : 29
    2004 : 31   -- an extra distractor row to make the environment richer

The change asked in the question equals (29-15) * 1_000_000 = 14_000_000.
"""

def build_database(db_path: str):
    # Remove any pre-existing database to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE aro_balances (
            year INTEGER PRIMARY KEY,
            balance_million REAL
        );
        """
    )

    # Insert synthetic data
    rows = [
        (2001, 23.0),
        (2002, 15.0),
        (2003, 29.0),
        (2004, 31.0),  # extra distractor year
    ]
    cur.executemany("INSERT INTO aro_balances(year, balance_million) VALUES(?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
