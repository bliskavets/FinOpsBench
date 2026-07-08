import argparse
import sqlite3
import os

"""
This script creates a very small SQLite database that contains exactly the
information required to answer the question:
    "As of December 31, 2012 what was the percentage change in net reserves from 2011?"

Schema (minimal version):
-------------------------------------------------------------
Table: asbestos_environment_reserves
    year                INTEGER     -- Calendar year (e.g. 2012)
    net_reserves_mil    REAL        -- Net reserves in millions of dollars

Only three rows (2010-2012) are inserted but the answer only needs 2011 & 2012.
-------------------------------------------------------------

The database file is written at the path provided via the --output argument
(default: synthetic_finance.db).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asbestos_environment_reserves (
            year            INTEGER PRIMARY KEY,
            net_reserves_mil REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the historical net reserve values (in millions)."""
    data = [
        (2010, 532.9),
        (2011, 480.2),
        (2012, 425.7),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO asbestos_environment_reserves (year, net_reserves_mil) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database with A&E reserve data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create DB & populate
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
