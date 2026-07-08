import argparse
import os
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Establish a connection to the SQLite database (create if it doesn't exist)."""
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def init_schema(conn: sqlite3.Connection):
    """Create the minimal schema necessary for the task."""
    cur = conn.cursor()
    # Drop the table if it already exists to keep generation idempotent
    cur.execute("DROP TABLE IF EXISTS nonvested_incentive_shares")

    # Core table holding the balance for each year (in shares, thousands)
    cur.execute(
        """
        CREATE TABLE nonvested_incentive_shares (
            year INTEGER PRIMARY KEY,
            shares_in_thousands INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert just enough data to answer the question (2013 & 2014 balances)."""
    cur = conn.cursor()

    data = [
        (2013, 1647),  # Balance at December 31, 2013
        (2014, 1837),  # Balance at December 31, 2014
    ]

    cur.executemany(
        "INSERT INTO nonvested_incentive_shares (year, shares_in_thousands) VALUES (?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the non-vested incentive/performance unit share balances."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # If a DB already exists at the output path, remove it to avoid schema conflicts
    if os.path.exists(args.output):
        os.remove(args.output)

    # Build DB
    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
