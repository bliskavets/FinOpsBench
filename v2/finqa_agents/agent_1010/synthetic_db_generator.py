import argparse
import sqlite3

"""
Synthetic Database Generator
---------------------------
This script creates the minimal SQLite database required to answer the question:
"What was the percentage change in rental expense for operating leases from 2008 to 2009?"

Schema (minimal version):
    rental_expenses(
        year INTEGER PRIMARY KEY,
        amount_million REAL   -- expense amount expressed in million USD
    )

Only the years that participate in (or provide context for) the computation are added.
"""

def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    # Enable foreign keys just in case (future-proof for augmented version)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def create_schema(conn: sqlite3.Connection):
    """Create the required tables."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_expenses (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic data rows necessary for computing the answer."""
    data = [
        (2007, 26.6),
        (2008, 49.0),
        (2009, 57.2),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO rental_expenses (year, amount_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for rental expense question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()