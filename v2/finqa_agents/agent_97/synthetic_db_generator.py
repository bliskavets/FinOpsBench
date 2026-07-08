import argparse
import os
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def initialize_schema(conn: sqlite3.Connection):
    """Create the tables required for the scenario."""
    cursor = conn.cursor()

    # Table to hold the yearly average IB & Other VaR diversification benefit (in millions)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS diversification_benefit (
            year INTEGER PRIMARY KEY,
            average_benefit_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data necessary to answer the question.

    While only 2009 and 2010 are strictly necessary to compute the requested change, a few
    additional rows are inserted to make the dataset look more realistic.
    """
    cursor = conn.cursor()

    # Clear any existing data to ensure idempotency
    cursor.execute("DELETE FROM diversification_benefit;")

    # Core data needed for the answer
    data = [
        (2008, 75.0),  # extra distracting data
        (2009, 82.0),  # value used in comparison
        (2010, 59.0),  # value used in comparison
        (2011, 68.0),  # extra distracting data
    ]

    cursor.executemany(
        "INSERT INTO diversification_benefit (year, average_benefit_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for diversification benefit scenario.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    # Ensure the output directory exists
    db_path = Path(args.output)
    if db_path.parent != Path(""):
        os.makedirs(db_path.parent, exist_ok=True)

    # Create and populate database
    conn = create_connection(str(db_path))
    try:
        initialize_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()