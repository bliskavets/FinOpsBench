import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to a SQLite database"""
    db_file = Path(db_path)
    # Ensure parent directory exists (helpful in some execution environments)
    if db_file.parent and not db_file.parent.exists():
        db_file.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create required tables for the synthetic finance environment."""
    cursor = conn.cursor()

    # Only the information necessary for the current question is modelled here.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS nonvested_shares (
            year INTEGER NOT NULL,
            share_type TEXT NOT NULL,
            shares_in_thousands INTEGER NOT NULL,
            PRIMARY KEY (year, share_type)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the database with the minimal data required to answer the question."""
    cursor = conn.cursor()

    # Insert the relevant rows for the non-vested incentive/performance unit shares.
    data = [
        (2012, "incentive_performance_unit", 1119),
        (2013, "incentive_performance_unit", 1647),
    ]

    cursor.executemany(
        """
        INSERT OR REPLACE INTO nonvested_shares (year, share_type, shares_in_thousands)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the environment.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite database will be saved."
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
