import argparse
import sqlite3

"""Synthetic Database Generator for Financial Scenario

This script builds a minimal SQLite database that contains only the
information required to answer the question:
    "How many segmented sales did the 5 largest customers account for in 2008?"

The relevant data items are:
1. 2008 segment net sales (in millions of dollars)
2. The percentage share of those net sales attributable to the five largest
   customers.

Two tables are created:
    1. segment_sales
       Columns:
           segment_id TEXT
           year       INTEGER
           net_sales_millions INTEGER

    2. customer_sales_share
       Columns:
           segment_id  TEXT
           year        INTEGER
           top_n       INTEGER       -- e.g., 5 for "five largest customers"
           share_pct   REAL          -- percentage value, e.g., 42.0 for 42%

Rows unrelated to the target answer can be added later in the augmented
version to increase complexity. For the initial environment only the rows
required for the correct computation are inserted.
"""

def build_database(db_path: str):
    # Connect (will create if the file does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.execute("DROP TABLE IF EXISTS segment_sales;")
    cur.execute("DROP TABLE IF EXISTS customer_sales_share;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE segment_sales (
            segment_id TEXT NOT NULL,
            year INTEGER NOT NULL,
            net_sales_millions INTEGER NOT NULL,
            PRIMARY KEY (segment_id, year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE customer_sales_share (
            segment_id TEXT NOT NULL,
            year INTEGER NOT NULL,
            top_n INTEGER NOT NULL,
            share_pct REAL NOT NULL,
            PRIMARY KEY (segment_id, year, top_n)
        );
        """
    )

    # Insert minimal data needed for the task
    segment_id = "home_and_networks_mobility"

    # Segment net sales (dollars in millions)
    net_sales_data = [
        (segment_id, 2008, 10086),
        (segment_id, 2007, 10014),  # included for completeness
    ]

    cur.executemany(
        "INSERT INTO segment_sales (segment_id, year, net_sales_millions) VALUES (?, ?, ?);",
        net_sales_data,
    )

    # Customer share data – share of net sales attributable to top 5 customers
    share_data = [
        (segment_id, 2008, 5, 42.0),
        (segment_id, 2007, 5, 42.0),  # same share as mentioned for 2007; not strictly needed but harmless
    ]

    cur.executemany(
        "INSERT INTO customer_sales_share (segment_id, year, top_n, share_pct) VALUES (?, ?, ?, ?);",
        share_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()