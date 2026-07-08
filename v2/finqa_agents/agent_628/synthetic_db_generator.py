import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the information
required to answer the question:
    "What is the percentage change in cash flow from operating activities from 2006 to 2007?"

The database consists of a single table:
    cash_flows
        year INTEGER PRIMARY KEY
        operating_cash_flow REAL  -- value in millions USD

Only the rows that are strictly needed for the computation (2006 and 2007)
are inserted.  Additional years will be added in the augmented generator.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flows (
            year INTEGER PRIMARY KEY,
            operating_cash_flow REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_initial_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required for the task."""
    rows = [
        (2006, 401.4),  # $401.4 million
        (2007, 673.0),  # $673.0 million
    ]
    conn.executemany("INSERT OR REPLACE INTO cash_flows (year, operating_cash_flow) VALUES (?, ?);", rows)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic financial SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create.")
    args = parser.parse_args()

    # Ensure parent directories exist
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
