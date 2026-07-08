import argparse
import sqlite3
import os

"""
This script generates a minimal SQLite database that contains just enough
structured data to answer the question:

"If the same changes to net income that occured in 2015 compared to 2014 recurred in 2016, what would 2016 net revenue have been?"

The answer can be derived from two independent facts:
1. The actual 2016 net revenue (in millions of dollars).
2. The change in net income between 2015 and 2014 (in millions of dollars).

Those facts are materialised in two tables:

Table: net_revenue
    year INTEGER PRIMARY KEY
    value_million REAL   -- the actual net revenue for that year in millions

Table: net_income_changes
    comparison TEXT PRIMARY KEY  -- e.g. "2015_vs_2014"
    delta_million REAL           -- change in net income (millions)

Only the rows strictly needed to compute the answer are inserted, keeping the
initial environment intentionally small.  Additional distracting data will be
added later in the augmented generator.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year INTEGER PRIMARY KEY,
            value_million REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_income_changes (
            comparison TEXT PRIMARY KEY,
            delta_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the actual 2016 net revenue from the scenario ($2,438.4 million)
    cur.execute(
        "INSERT OR REPLACE INTO net_revenue (year, value_million) VALUES (?, ?);",
        (2016, 2438.4),
    )

    # Insert the net-income change between 2015 and 2014 (+$0.6 million)
    cur.execute(
        "INSERT OR REPLACE INTO net_income_changes (comparison, delta_million) VALUES (?, ?);",
        ("2015_vs_2014", 0.6),
    )

    conn.commit()


def build_database(path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database that will be generated.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
