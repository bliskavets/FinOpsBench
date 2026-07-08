import argparse
import sqlite3
import os

"""Synthetic database generator (step 2)
This script creates the minimal SQLite database required to answer the question:
    "What was the percentage change in rent expenses included in selling , general and administrative expense from 2015 to 2016?"

Schema
------
Table: rent_expense_sgna
    year INTEGER PRIMARY KEY
    rent_million REAL      -- value of rent expense for the year, expressed in millions of USD

Only the rows that are strictly required to solve the task are inserted (2015 and 2016).  
We also add 2014 because it was mentioned in the narrative and may be useful for potential follow-up questions, but it is not strictly necessary.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rent_expense_sgna (
            year INTEGER PRIMARY KEY,
            rent_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        (2014, 59.0),
        (2015, 83.0),
        (2016, 109.0),
    ]
    conn.executemany("INSERT OR REPLACE INTO rent_expense_sgna(year, rent_million) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB for rent expense question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    # Ensure the output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()