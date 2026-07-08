import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database containing the information
necessary to answer the question:
    "what would 2011 interest payments be based on the rate of change in 2009 to 2010?"

For the basic (non-augmented) environment we only need one table that stores the
historical interest-payment amounts reported by the company.  The agent will be
able to retrieve 2009 and 2010 values through tools built on top of this table
and then compute the projected 2011 figure.

Schema
------
interest_payments
    year              INTEGER PRIMARY KEY
    amount_million    REAL      -- interest paid in that year, in millions of USD

Rows inserted (derived from scenario text)
-----------------------------------------
2008 : 228.0
2009 : 201.0
2010 : 189.0
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_payments (
            year            INTEGER PRIMARY KEY,
            amount_million  REAL
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    data = [
        (2008, 228.0),
        (2009, 201.0),
        (2010, 189.0),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO interest_payments (year, amount_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()