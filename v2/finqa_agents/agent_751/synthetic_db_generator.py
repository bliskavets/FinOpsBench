import argparse
import sqlite3

"""
This script creates a minimal SQLite database that contains
just enough information to answer the question:
"What is the percentage change in gross reserves from 2011 to 2012?"

For the initial (non-augmented) environment we only store the two
relevant data points in a single table called `gross_reserves`.
The augmented version created later will add more complexity.
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table for gross reserves
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS gross_reserves (
            year INTEGER PRIMARY KEY,
            amount REAL
        )
        """
    )

    # Insert the required data (amounts are in millions)
    data = [
        (2011, 499.9),
        (2012, 442.8)
    ]
    cur.executemany("INSERT OR REPLACE INTO gross_reserves (year, amount) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written"
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
