import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains exactly the data required
for the current question:

"For 2017, were available-for-sale (AFS) securities on average greater than
held-to-maturity (HTM) securities?"

Schema
======
1. investment_securities_average
   - year INTEGER
   - category TEXT   -- 'AFS' or 'HTM'
   - amount_millions INTEGER  -- amount expressed in millions of USD

Only the rows essential to the comparison are inserted.
"""

DATA = [
    # year, category, amount (in millions)
    (2017, "AFS", 219_345),
    (2017, "HTM", 47_927),
]

def create_connection(db_path: str):
    conn = sqlite3.connect(db_path)
    # Enable foreign keys in case they are needed later in the augmented version
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def initialize_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_securities_average (
            year INTEGER NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('AFS','HTM')),
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Clean slate if script is re-run
    cur.execute("DELETE FROM investment_securities_average;")
    cur.executemany(
        "INSERT INTO investment_securities_average (year, category, amount_millions) VALUES (?,?,?);",
        DATA,
    )
    conn.commit()


def main(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    try:
        initialize_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    main(args.output)
