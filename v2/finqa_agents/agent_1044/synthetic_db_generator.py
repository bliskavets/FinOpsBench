"""Synthetic DB generator for the financial scenario.

Creates a SQLite database with the minimal schema required to answer the
percentage change in net revenue from 2015 to 2016.

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""

import argparse
import sqlite3
from pathlib import Path


def build_schema(conn: sqlite3.Connection):
    """Create the tables necessary for the task."""
    cur = conn.cursor()
    # Table holding yearly net revenue figures (in millions of dollars)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data relevant to the question."""
    cur = conn.cursor()
    data = [
        (2015, 5829.0),  # Net revenue for 2015 in millions
        (2016, 6179.0),  # Net revenue for 2016 in millions
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO net_revenue (year, amount_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to generate (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure containing directory exists
    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create the DB
    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
