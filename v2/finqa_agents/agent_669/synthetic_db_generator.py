import argparse
import sqlite3

"""
This script generates a tiny SQLite database that contains just enough
information to compute the percentage change in net revenue between 2016
and 2017.  The database is intentionally minimal at this stage (step 2).
Later, in the augmented version, we will add more tables and data to make
reasoning harder.

Schema
------
Table: net_revenue
    year                INTEGER PRIMARY KEY  -- the fiscal year
    amount_millions     REAL                 -- net revenue in millions of USD

Rows inserted
-------------
    (2016, 6179)
    (2017, 6318)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year            INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    data = [
        (2016, 6179.0),
        (2017, 6318.0),
    ]
    cur.executemany("INSERT OR REPLACE INTO net_revenue (year, amount_millions) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the scenario (step 2).")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
