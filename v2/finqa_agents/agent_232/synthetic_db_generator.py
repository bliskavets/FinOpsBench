import argparse
import sqlite3

"""
Synthetic Database Generator (Base Version)
------------------------------------------
This script creates a very small SQLite database that contains only the
information strictly required to answer the question:
    "What is the net change in net revenue during 2016?"

Schema
======
Table: net_revenue_by_year
---------------------------------
| year  INTEGER PRIMARY KEY      |
| amount_millions  INTEGER       |
---------------------------------
Two rows are inserted:
    • 2015 ➜ 1666 (in millions)
    • 2016 ➜ 1542 (in millions)

Net change can later be calculated as 1542 ‑ 1666 = ‑124.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Enable foreign keys just in case we extend later
    cur.execute("PRAGMA foreign_keys = ON;")

    # Drop table if it already exists (for idempotency)
    cur.execute("DROP TABLE IF EXISTS net_revenue_by_year;")

    # Create the minimal table needed
    cur.execute(
        """
        CREATE TABLE net_revenue_by_year (
            year INTEGER PRIMARY KEY,
            amount_millions INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    data = [
        (2015, 1666),
        (2016, 1542),
    ]
    cur.executemany(
        "INSERT INTO net_revenue_by_year (year, amount_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    # Create the database file (overwrite if exists)
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
