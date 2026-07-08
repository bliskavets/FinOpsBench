import argparse
import sqlite3

"""
This script creates a minimal SQLite database that contains the data
required to answer the dividend-related question for Humana Inc.

Schema
------
Table: dividends
    year                INTEGER  PRIMARY KEY
    amount_per_share    REAL     -- dividend amount per share (USD)
    total_amount_millions REAL   -- total dividend amount paid (USD millions)

Only the rows that are essential for computing the 2014 issued share
count are inserted, but the table is structured so that it can be
extended later.
"""

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS dividends;")

    # Create the dividends table
    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            amount_per_share REAL NOT NULL,
            total_amount_millions REAL NOT NULL
        );
        """
    )

    # Insert required rows
    dividend_rows = [
        (2014, 1.10, 170.0),
        (2015, 1.14, 170.0),
        (2016, 1.16, 172.0),
    ]
    cur.executemany(
        "INSERT INTO dividends (year, amount_per_share, total_amount_millions) VALUES (?, ?, ?);",
        dividend_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
