import argparse
import sqlite3
import os

"""
Synthetic database generator for the initial (non-augmented) environment.
It creates the minimal schema and data required to calculate the growth
rate in net revenue for Entergy Corporation between 2002 and 2003.

Schema
------
Table: net_revenue
    year INTEGER PRIMARY KEY  -- fiscal year
    amount REAL               -- net revenue in millions of dollars
"""

def build_database(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove existing database if present to allow clean re-creation
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year INTEGER PRIMARY KEY,
            amount REAL
        );
        """
    )

    # Insert the two relevant rows taken from the scenario table
    data = [
        (2002, 4209.6),  # amount in millions USD
        (2003, 4214.5)
    ]
    cur.executemany("INSERT INTO net_revenue (year, amount) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Entergy scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()