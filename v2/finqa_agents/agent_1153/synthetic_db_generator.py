import argparse
import os
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    # Ensure the parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the minimal tables necessary to represent the scenario."""
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Insert the synthetic data needed to answer the question."""
    cursor = conn.cursor()

    # Values sourced from the scenario description
    data = [
        (2006, 466.1),  # 2006 net revenue (in millions)
        (2007, 486.9),  # 2007 net revenue (in millions)
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO net_revenue (year, amount) VALUES (?, ?);",
        data,
    )
    conn.commit()


def generate_database(db_path: str):
    conn = create_connection(db_path)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the financial scenario."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    # Remove existing DB if present to ensure reproducibility
    if os.path.exists(args.output):
        os.remove(args.output)

    generate_database(args.output)
