import argparse
import sqlite3
import os

"""
Synthetic Database Generator
---------------------------
This script creates a small SQLite database that contains the historical
number of common shares granted by the company for several fiscal years.
Only the data that are required to answer the question *"what was the
average shares the company granted of common stock from 2002 to 2004"*
are inserted, but the schema is generic enough to be extended later in
the augmented version.

The database contains a single table:
    share_grants(year INTEGER PRIMARY KEY, shares INTEGER)

Rows added (year → shares):
    2002 →  40,852
    2003 → 333,712
    2004 → 315,452
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    # Remove existing database if present to ensure idempotency during tests
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Create table to hold yearly share-grant information
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_grants (
            year   INTEGER PRIMARY KEY,
            shares INTEGER NOT NULL
        );
        """
    )

    # Insert the data relevant for the years 2002-2004
    data = [
        (2002,  40852),
        (2003, 333712),
        (2004, 315452),
    ]
    cur.executemany("INSERT INTO share_grants(year, shares) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
