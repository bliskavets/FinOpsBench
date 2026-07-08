import sqlite3
import argparse
import os

"""
Synthetic Database Generator
---------------------------
This script creates a minimal SQLite database that contains the numerical
information needed to answer the question:
    "what was the percentage growth in the cash dividends from 2009 to 2010".

Schema (v1 – non-augmented):
    dividends
        year                INTEGER PRIMARY KEY
        cash_dividend_musd  REAL     -- dividend amount in millions of USD

Only three rows are required for the initial environment:
        2009 → 56
        2010 → 71
        2011 → 78

The values are taken directly from the scenario description.  We store them as
numeric values (REAL) to allow arithmetic processing later by the tools.
"""

def build_database(db_path: str):
    # Remove existing DB so that repeated runs start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            cash_dividend_musd REAL NOT NULL
        );
        """
    )

    # Populate with the three dividend figures found in the scenario
    data = [
        (2009, 56.0),
        (2010, 71.0),
        (2011, 78.0),
    ]
    cur.executemany("INSERT INTO dividends (year, cash_dividend_musd) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
