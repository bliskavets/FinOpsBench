import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database sufficient to answer the question:
"What was the aggregate net sales in 2008?"

Two tables are generated:
1. segment_net_sales(year INTEGER PRIMARY KEY, net_sales_million REAL)
2. customer_concentration(year INTEGER PRIMARY KEY, top5_percent REAL)

The answer equals:
segment_net_sales.net_sales_million for 2008 * customer_concentration.top5_percent for 2008 / 100
"""

def create_tables(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_net_sales (
            year INTEGER PRIMARY KEY,
            net_sales_million REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS customer_concentration (
            year INTEGER PRIMARY KEY,
            top5_percent REAL  -- percentage of segment net sales coming from 5 largest customers
        );
        """
    )
    conn.commit()


def populate_data(conn):
    """Insert deterministic synthetic data points."""
    cur = conn.cursor()
    # Insert segment net sales figures (values come from the scenario/table snippet)
    segment_sales = [
        (2007, 10014.0),
        (2008, 10086.0),
        (2009, 7963.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO segment_net_sales (year, net_sales_million) VALUES (?, ?);",
        segment_sales,
    )

    # Insert percentage of sales attributable to 5 largest customers
    customer_percents = [
        (2007, 39.0),  # made-up but plausible
        (2008, 41.0),  # comes from scenario description
        (2009, 42.0),  # made-up
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO customer_concentration (year, top5_percent) VALUES (?, ?);",
        customer_percents,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    # Remove existing database if present to allow re-generation
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
