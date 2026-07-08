import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (basic version)
-------------------------------------------
This script creates a lightweight SQLite database that contains only the
information required to compute the percentage of restricted stock that was
cancelled in a given year (here, 2013).

Schema
------
Table: restricted_stock_stats
    year            INTEGER  PRIMARY KEY
    balance_begin   INTEGER  -- balance of restricted stock at beginning of the year
    cancelled       INTEGER  -- number of shares/units cancelled during the year

Only three rows (2011-2013) are inserted, mirroring the snippet in the scenario.
Although the task can be solved with the 2013 row alone, having extra rows will
allow future extensions (for instance, if an agent decides to compare across
years).

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
If --output is omitted, "synthetic_finance.db" will be created in the current
working directory.
"""

def create_connection(db_path: Path):
    """Create a SQLite connection (the database file is created if it does not exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the minimal table needed for the task."""
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS restricted_stock_stats (
            year INTEGER PRIMARY KEY,
            balance_begin INTEGER NOT NULL,
            cancelled INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data corresponding to the scenario for years 2011-2013."""
    cursor = conn.cursor()
    data = [
        (2011, 2_728_290, 1_167),   # 2011 figures from scenario table
        (2012, 2_804_901, 200_284), # 2012 figures (cancelled includes parentheses in text)
        (2013, 2_804_901, 3_267),   # 2013 figures
    ]

    cursor.executemany(
        """
        INSERT OR REPLACE INTO restricted_stock_stats(year, balance_begin, cancelled)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = create_connection(db_path)

    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database successfully created at: {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
