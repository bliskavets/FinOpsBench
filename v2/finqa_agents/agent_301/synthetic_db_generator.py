import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the JPMorgan Wholesale Credit Scenario
---------------------------------------------------------------------
This script creates a tiny SQLite database that contains exactly the
numerical data required to compute the answer to the question:
    "What was the percentage change in loans reported from 2012 to 2013?"

Table created
-------------
wholesale_loans_reported
    year               INTEGER  -- 2012, 2013, ...
    amount_millions    REAL     -- reported loan amount for that year

Only two rows (2012 and 2013) are inserted.  The numbers come from the
"loans 2013 reported" line in the original table contained in the
scenario description (values are in millions).

The database file is stored at the path supplied by the --output flag
(default: synthetic_finance.db).
"""

def create_database(db_path: str):
    # If a database already exists at the path, remove it so we start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE wholesale_loans_reported (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Data derived from the scenario table (values are in millions)
    data = [
        (2012, 313_183.0),  # December 31, 2012 value for "loans 2013 reported"
        (2013, 321_564.0)   # December 31, 2013 value for "loans 2013 reported"
    ]

    cur.executemany(
        "INSERT INTO wholesale_loans_reported (year, amount_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
