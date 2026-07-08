import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains only the data
necessary to determine whether the company’s consolidated net sales grew from
2007 to 2009 and by what percentage.

Schema (first version):
1. segment_sales
   - year INTEGER PRIMARY KEY
   - sales_millions REAL                -- segment net sales for that year

2. segment_share
   - year INTEGER PRIMARY KEY
   - share_of_consolidated REAL         -- segment sales as a fraction of consolidated sales (e.g. 0.32 for 32%)

With these two tables an analyst (or agent) can reconstruct a proxy for the
company’s consolidated net sales for each year by multiplying the segment’s
sales by its share value.  Growth between 2007 and 2009 can then be evaluated.
"""

SEGMENT_SALES_DATA = {
    2007: 7729.0,   # dollars in millions
    2008: 8093.0,
    2009: 7008.0,
}

SEGMENT_SHARE_DATA = {
    2007: 0.21,   # 21%
    2008: 0.27,   # 27%
    2009: 0.32,   # 32%
}


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS segment_sales;")
    cur.execute("DROP TABLE IF EXISTS segment_share;")

    cur.execute(
        """
        CREATE TABLE segment_sales (
            year INTEGER PRIMARY KEY,
            sales_millions REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE segment_share (
            year INTEGER PRIMARY KEY,
            share_of_consolidated REAL
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO segment_sales (year, sales_millions) VALUES (?, ?);",
        [(yr, val) for yr, val in SEGMENT_SALES_DATA.items()],
    )

    cur.executemany(
        "INSERT INTO segment_share (year, share_of_consolidated) VALUES (?, ?);",
        [(yr, val) for yr, val in SEGMENT_SHARE_DATA.items()],
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite database file to create")
    args = parser.parse_args()

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()