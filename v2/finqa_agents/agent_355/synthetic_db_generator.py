import argparse
import sqlite3
import os

"""
This script creates a **minimal** synthetic SQLite database that contains
exactly the data required to answer the question:
    "What was the average bad debt allowance for the past three years, in thousands?"

Schema
------
Table: bad_debt_allowance
    year INTEGER PRIMARY KEY
    balance_thousand INTEGER  -- balance at 31-Dec of the given year, in thousands of USD

Content
-------
For the base (non-augmented) environment we only insert the three rows that are
actually needed to compute the answer. The augmented generator that will be
constructed later will extend this schema with more distracting tables and data.
"""

def create_db(db_path: str):
    # If a previous file exists, remove it so the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single required table
    cur.execute(
        """
        CREATE TABLE bad_debt_allowance (
            year INTEGER PRIMARY KEY,
            balance_thousand INTEGER NOT NULL
        );
        """
    )

    # Insert the three relevant rows (values taken from the disclosure table)
    data = [
        (2010, 22505),
        (2011, 24412),
        (2012, 20406),
    ]
    cur.executemany("INSERT INTO bad_debt_allowance VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the base environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
