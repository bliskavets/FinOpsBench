import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
----------------------------------------------
This script creates the minimum schema necessary to answer the question:
    "What is the dollar amount in millions of letters of credit that can be issued under the August 2021 credit facility?"

We model a single table `credit_facilities` that stores, for every revolving credit facility of the company:
    * id                INTEGER PRIMARY KEY
    * name              TEXT  – human readable name
    * amount_million    INTEGER – total borrowing capacity in millions of dollars
    * expiration_date   TEXT (YYYY-MM-DD)
    * loc_percentage    INTEGER – percentage of the borrowing capacity that may be issued as letters of credit

The answer can then be obtained by:   amount_million * loc_percentage / 100.
Only the facility that expires in August 2021 is inserted, exactly mirroring the scenario.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_facilities (
            id              INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            amount_million  INTEGER NOT NULL,
            expiration_date TEXT NOT NULL,
            loc_percentage  INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the single relevant facility – the one scheduled to expire in August 2021.
    cur.execute(
        """
        INSERT INTO credit_facilities (name, amount_million, expiration_date, loc_percentage)
        VALUES (?, ?, ?, ?)
        """,
        (
            "August 2021 Credit Facility",  # name
            150,                            # borrowing capacity in millions
            "2021-08-31",                  # expiration date
            50                              # percentage usable for LOC
        ),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database (initial version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create.",
    )
    args = parser.parse_args()

    # Remove existing file to start fresh.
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