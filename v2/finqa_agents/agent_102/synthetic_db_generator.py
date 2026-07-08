"""synthetic_db_generator.py

This script creates a minimal SQLite database that models a subset of
Citigroup's contractual-obligation disclosure for the years 2009 and 2010.
Only the information needed to answer the question
    "What was the percentage increase in the operating lease obligations from
    2009 to 2010?"
is stored.  The database nonetheless follows a realistic structure that could
be easily expanded later.

The schema comprises a single table:

    contractual_obligations(
        year                INTEGER,   -- calendar year of the obligation
        category            TEXT,      -- e.g. "operating lease obligations"
        amount_million      REAL       -- amount expressed in millions of USD
    )

Two rows are inserted for the category "operating lease obligations" covering
2009 and 2010.

Run the script with the --output argument to specify the SQLite file name.
By default the database will be written to a file named
``synthetic_finance.db``.
"""

import argparse
import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection (file will be created if it does not exist)."""
    # Ensure the parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the database schema necessary for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            year            INTEGER NOT NULL,
            category        TEXT    NOT NULL,
            amount_million  REAL    NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection) -> None:
    """Insert the minimal data set required for answering the question."""
    seed_rows = [
        (2009, "operating lease obligations", 1328),
        (2010, "operating lease obligations", 1470),
    ]

    conn.executemany(
        """
        INSERT OR REPLACE INTO contractual_obligations (year, category, amount_million)
        VALUES (?, ?, ?);
        """,
        seed_rows,
    )
    conn.commit()


def main(db_path: str) -> None:
    """Create the SQLite database and populate it with seed data."""
    with create_connection(db_path) as conn:
        create_schema(conn)
        populate_seed_data(conn)
    print(f"Synthetic finance database created at: {os.path.abspath(db_path)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite finance database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
