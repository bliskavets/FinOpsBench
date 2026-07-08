import argparse
import sqlite3

"""Synthetic Database Generator for the financial cross-border outstandings scenario.

This script builds a minimal SQLite database that contains exactly the pieces of
information required to answer the question:
    "What are the consolidated total assets as of December 31, 2008?"

To compute this, one needs:
1. The total cross-border outstandings for 2008 (in millions of dollars).
2. The percentage that this amount represents of consolidated total assets in 2008.

Total assets (in millions) = cross_border_outstandings / (percentage / 100).

The database therefore holds two small tables:
    cross_border_totals(year INTEGER PRIMARY KEY, amount_million REAL)
    cross_border_percentages(year INTEGER PRIMARY KEY, percentage REAL)  -- percentage value such as 5 for 5%

Only the years 2006-2008 are inserted, mirroring the data in the scenario.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cross_border_totals (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cross_border_percentages (
            year INTEGER PRIMARY KEY,
            percentage REAL NOT NULL  -- stored as whole number, e.g., 5 for 5%
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Data derived from the scenario table and narrative (all figures in millions of USD)
    totals_data = [
        (2006, 9746.0),
        (2007, 17027.0),
        (2008, 7880.0),
    ]

    percentage_data = [
        (2006, 9.0),   # 9%
        (2007, 12.0),  # 12%
        (2008, 5.0),   # 5%
    ]

    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO cross_border_totals VALUES (?, ?);", totals_data)
    cur.executemany("INSERT OR REPLACE INTO cross_border_percentages VALUES (?, ?);", percentage_data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
