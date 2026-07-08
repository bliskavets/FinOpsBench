import argparse
import os
import sqlite3

"""
This script generates a minimal SQLite database that contains the information
needed to answer the question about Entergy Arkansas, Inc.'s change in net
revenue between 2015 and 2016.

The database (default name: synthetic_finance.db) contains a single table
`company_net_revenue` with the following schema:

    company_name TEXT  -- name of the company
    year         INT   -- fiscal year
    net_revenue  REAL  -- net revenue for the year (in millions USD)

Although only two rows are strictly required, we also insert some
irrelevant rows for other companies/years to make the dataset look slightly
more realistic (these will be expanded further in the augmented version).
"""

def create_database(db_path: str):
    # Remove the file if it already exists to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE company_net_revenue (
            company_name TEXT NOT NULL,
            year         INTEGER NOT NULL,
            net_revenue  REAL NOT NULL,
            PRIMARY KEY (company_name, year)
        );
        """
    )

    # Insert the key rows for Entergy Arkansas, Inc.
    data = [
        ("Entergy Arkansas, Inc.", 2015, 1362.2),
        ("Entergy Arkansas, Inc.", 2016, 1520.5),

        # A few distractor rows for other companies / years
        ("Some Utility Co.", 2015, 820.1),
        ("Some Utility Co.", 2016, 899.4),
        ("Another Power LLC", 2016, 430.0),
    ]

    cur.executemany(
        """INSERT INTO company_net_revenue (company_name, year, net_revenue)
             VALUES (?, ?, ?);""",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for QA tasks.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
