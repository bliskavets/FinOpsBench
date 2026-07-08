import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    # Enable foreign key constraints just in case we add related tables later
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def initialise_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the valuation-allowance scenario."""
    cur = conn.cursor()

    # One simple table for valuation allowance balances over time
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS valuation_allowance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,   -- ISO format date string YYYY-MM-DD
            balance INTEGER NOT NULL     -- Balance in whole currency units
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the specific balances necessary to answer the question."""
    cur = conn.cursor()

    balances = [
        ("2010-01-01", 25621),  # balance at January 1 2010
        ("2010-12-31", 23788),  # balance at December 31 2010
        ("2011-12-31", 21579),  # balance at December 31 2011
        ("2012-12-31", 19520),  # balance at December 31 2012
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO valuation_allowance (date, balance) VALUES (?, ?);",
        balances,
    )

    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(output_path)
    try:
        initialise_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for valuation allowance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    main(args.output)
