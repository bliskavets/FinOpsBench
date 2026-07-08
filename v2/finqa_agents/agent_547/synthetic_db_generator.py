import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the PPG credit-related scenario.

This script builds a small SQLite database that contains exactly the
pieces of information required to answer the question:
    "What is the total outstanding letters of credit , surety bonds , and guarantees?"

Two separate tables are created so that an agent must gather information
from both tables and combine them:

1. credit_commitments
   -------------------------------------------------------------
   | year INTEGER PRIMARY KEY | letters_surety_million REAL    |
   -------------------------------------------------------------
   Holds the outstanding amount of letters of credit and surety bonds
   for each year.

2. guarantees
   -------------------------------------------------------------
   | year INTEGER PRIMARY KEY | guarantees_million REAL        |
   -------------------------------------------------------------
   Holds the outstanding guarantees amount for each year.

Data populated (in millions):
   year | letters_surety | guarantees
   ----------------------------------
   2010 | 117            |  92
   2011 | 122            |  90   <- the figures the correct answer is based on
   2012 | 119            |  96

Additional years (2010) are included as decoys to force the agent to
pick the correct matching year.

The correct answer is therefore:
   (letters_surety_2011 + guarantees_2011) * 1_000_000 = 212,000,000
"""

def create_tables(conn: sqlite3.Connection):
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_commitments (
            year INTEGER PRIMARY KEY,
            letters_surety_million REAL
        );
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS guarantees (
            year INTEGER PRIMARY KEY,
            guarantees_million REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cursor = conn.cursor()

    # Data set for letters of credit & surety bonds (amounts in millions)
    letters_data = [
        (2010, 117.0),
        (2011, 122.0),  # <- figure relevant to the correct answer
        (2012, 119.0),
    ]

    # Data set for guarantees outstanding (amounts in millions)
    guarantees_data = [
        (2010, 92.0),
        (2011, 90.0),   # <- figure relevant to the correct answer
        (2012, 96.0),
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO credit_commitments (year, letters_surety_million) VALUES (?, ?);",
        letters_data,
    )
    cursor.executemany(
        "INSERT OR REPLACE INTO guarantees (year, guarantees_million) VALUES (?, ?);",
        guarantees_data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for PPG scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    # Ensure directory exists
    db_path = args.output
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()