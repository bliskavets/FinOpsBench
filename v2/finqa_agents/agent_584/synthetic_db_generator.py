import sqlite3
import argparse
import os

"""
synthetic_db_generator.py
------------------------
This script builds the *initial* (non-augmented) SQLite database that will be
used by the environment.  Only the information strictly required to answer the
question – MST net sales for the years 2013-2015 – is stored.  A single table
`mst_financials` is created with the following schema:

    CREATE TABLE mst_financials (
        year                INTEGER PRIMARY KEY,
        net_sales_millions  INTEGER NOT NULL
    );

Rows for the three years are then inserted.

Run with (for example):

    python synthetic_db_generator.py --output synthetic_finance.db

The script will overwrite any existing file at the provided path.
"""

NET_SALES_DATA = {
    2013: 9037,
    2014: 8732,
    2015: 9091,
}

def build_database(db_path: str):
    # Remove existing db file to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE mst_financials (
            year                INTEGER PRIMARY KEY,
            net_sales_millions  INTEGER NOT NULL
        );
        """
    )

    # Insert data
    for year, sales in NET_SALES_DATA.items():
        cur.execute(
            "INSERT INTO mst_financials(year, net_sales_millions) VALUES(?, ?);",
            (year, sales)
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic MST finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
