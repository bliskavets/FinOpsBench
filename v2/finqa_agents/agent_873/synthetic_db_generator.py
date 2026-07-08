import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the financial lease-commitment scenario.
This script creates a minimal SQLite database that contains only the data
needed to answer the question:
«What was the percentage change in rent expense under operating leases
from 2011 to 2012?»

Schema (v1 – non-augmented):
    rent_expense (
        year INTEGER PRIMARY KEY,   -- fiscal year
        amount_million INTEGER      -- rent expense in millions of USD
    )

Rows inserted (all values come directly from the scenario excerpt):
    2010 : 271
    2011 : 338
    2012 : 488

The script takes one argument `--output` – the path of the SQLite file to
create (default is synthetic_finance.db when used by the evaluation
harness). If the file already exists it will be overwritten.
"""

def create_database(db_path: str):
    # Remove the database if it already exists to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the necessary table
    cur.execute(
        """
        CREATE TABLE rent_expense (
            year INTEGER PRIMARY KEY,
            amount_million INTEGER
        )
        """
    )

    # Insert the figures exactly as stated in the scenario text (in millions)
    rent_data = [
        (2010, 271),
        (2011, 338),
        (2012, 488),
    ]
    cur.executemany("INSERT INTO rent_expense (year, amount_million) VALUES (?, ?)", rent_data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for lease commitment scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
