import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script creates a minimal SQLite database that is sufficient to answer the
question:

    "What is the change in weighted average shares outstanding for diluted net
    earnings per share between 2005 and 2006, in millions?"

Schema
------
Only one table is required at this stage:
    diluted_shares (
        year INTEGER PRIMARY KEY,
        diluted REAL  -- weighted average shares outstanding for diluted EPS (in millions)
    )

Rows inserted (values in millions):
    (2005, 249.8)
    (2006, 245.4)
    (2007, 237.5)

The database is saved to the path provided via --output (default: synthetic_finance.db).
"""

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection (overwrite if exists)."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # Always start from a clean database
    if db_path.exists():
        db_path.unlink()
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    """Create the required table."""
    conn.execute(
        """
        CREATE TABLE diluted_shares (
            year INTEGER PRIMARY KEY,
            diluted REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the sample data sufficient to solve the task."""
    data = [
        (2005, 249.8),
        (2006, 245.4),
        (2007, 237.5),
    ]
    conn.executemany("INSERT INTO diluted_shares (year, diluted) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for EPS shares question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    conn = create_connection(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
