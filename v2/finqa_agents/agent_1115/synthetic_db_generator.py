import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required to answer the question.
    Table: goodwill_balances
        - year INTEGER PRIMARY KEY
        - carrying_value INTEGER  -- value is already expressed in whole dollars (thousands in the source text)
    """
    conn.executescript(
        """
        DROP TABLE IF EXISTS goodwill_balances;
        CREATE TABLE goodwill_balances (
            year INTEGER PRIMARY KEY,
            carrying_value INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    """Insert the balances for the required years 2012 and 2013."""
    data = [
        (2012, 1_934_232),  # Balance at Dec 31 2012
        (2013, 1_791_809),  # Balance at Dec 31 2013
    ]
    conn.executemany(
        "INSERT INTO goodwill_balances (year, carrying_value) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database with goodwill balances.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    # Establish connection (will create the file)
    conn = sqlite3.connect(str(args.output))

    try:
        create_schema(conn)
        populate_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
