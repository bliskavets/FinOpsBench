import argparse
import sqlite3
import os

"""
Synthetic Database Generator
===========================
This script creates a SQLite database that contains only the information that is
necessary to calculate the percentage change in the estimated fair value of the
company's cash-flow hedges from 2005 to 2006.

Schema
------
Table: cash_flow_hedges
    year INTEGER PRIMARY KEY
    fair_value_million REAL  -- the estimated fair value (asset) in USD millions

Only two rows (for 2005 and 2006) are required to solve the target question, so
those are the rows that are inserted.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    """Open a connection to the SQLite database (creating the file if needed)."""
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    return sqlite3.connect(db_path)

def create_schema(conn: sqlite3.Connection):
    """Create the database schema needed for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_hedges (
            year INTEGER PRIMARY KEY,
            fair_value_million REAL
        )
        """
    )
    conn.commit()

def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data relevant to the question."""
    data = [
        (2005, 5.2),  # fair value in millions for 2005
        (2006, 4.9),  # fair value in millions for 2006
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO cash_flow_hedges (year, fair_value_million) VALUES (?, ?)",
        data,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()