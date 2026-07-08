import argparse
import sqlite3
import os

"""
This script creates a lightweight SQLite database that contains only the
information necessary to determine the percentage change in the company’s
"total long-term debt net of unamortized discounts" between 2012 and 2013.

Schema (v1 – non-augmented):
---------------------------------------------------------------------
Table: long_term_debt_net
    year INTEGER  -- calendar year of the balance sheet value
    amount REAL   -- value in millions of USD
PRIMARY KEY (year)
---------------------------------------------------------------------
Rows inserted (values in millions):
    2012 | 6308
    2013 | 6152

The script can be executed directly:
    python synthetic_db_generator.py --output synthetic_finance.db
It will overwrite an existing file with the same name.
"""

def create_database(db_path: str):
    # Remove existing database if present to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE long_term_debt_net (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        )
        """
    )

    # Insert the two required rows
    debt_rows = [
        (2012, 6308.0),  # amount in millions for 2012
        (2013, 6152.0)   # amount in millions for 2013
    ]
    cur.executemany("INSERT INTO long_term_debt_net (year, amount) VALUES (?, ?)", debt_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
