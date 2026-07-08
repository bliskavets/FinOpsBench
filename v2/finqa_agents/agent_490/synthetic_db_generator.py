import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

This script builds a minimal SQLite database that contains only the
information required to compute the ratio of the outstanding surety bonds
for the investee-parent group in 2010 versus 2009.

Schema
======
1. surety_bonds  – stores the outstanding surety bond amounts (in millions)
                  written for the reporting company by the investee company
                  and its parent.
   Columns:
       year                INTEGER PRIMARY KEY
       outstanding_amount  REAL     -- expressed in USD millions

Data
====
Two rows – one for each year that appears in the disclosure.
    2009 : 775.2
    2010 : 855.0

The numbers exactly mirror the 10-K snippet so that any downstream tool can
retrieve them and calculate the desired ratio.
"""

def build_database(path: str) -> None:
    # If an old DB is present, wipe it so that reruns are idempotent.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Create table
    cur.execute(
        """
        CREATE TABLE surety_bonds (
            year                INTEGER PRIMARY KEY,
            outstanding_amount  REAL NOT NULL  -- stored in USD millions
        );
        """
    )

    # 2. Insert the two necessary rows
    rows = [
        (2009, 775.2),
        (2010, 855.0),
    ]
    cur.executemany("INSERT INTO surety_bonds (year, outstanding_amount) VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for surety-bond analysis.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()