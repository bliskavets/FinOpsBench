#!/usr/bin/env python
"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains share-count information for
CME Group’s various classes of Class B common stock for the years 2009 and
2010.  The database is sufficient to answer the question:

    "What is the percentage of class b-3 common stock in relation with the
     total class b common stocks in 2009?"

Run as:

    python synthetic_db_generator.py --output synthetic_finance.db

The script is idempotent – if the file already exists it will be overwritten.
"""

import argparse
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Static data required for the task.  All numbers are expressed in thousands.
# ---------------------------------------------------------------------------
CAPITAL_STOCK_ROWS = [
    # stock_class,          year, shares_thousands
    ("class b-1 common stock", 2009, 0.6),
    ("class b-2 common stock", 2009, 0.8),
    ("class b-3 common stock", 2009, 1.3),
    ("class b-4 common stock", 2009, 0.4),
    # We also include the 2010 figures so that the database is not completely
    # trivial (helps during later augmentation and potential agent traps).
    ("class b-1 common stock", 2010, 0.6),
    ("class b-2 common stock", 2010, 0.8),
    ("class b-3 common stock", 2010, 1.3),
    ("class b-4 common stock", 2010, 0.4),
]


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the schema for the synthetic database."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_stock (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_class     TEXT    NOT NULL,
            year            INTEGER NOT NULL,
            shares_thousands REAL   NOT NULL
        );
        """
    )
    conn.commit()


def populate_static_data(conn: sqlite3.Connection) -> None:
    """Insert the static rows defined above into the database."""
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO capital_stock (stock_class, year, shares_thousands)
        VALUES (?, ?, ?);
        """,
        CAPITAL_STOCK_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    # Delete existing file to ensure a clean build.
    if db_path.exists():
        db_path.unlink()

    # Create directories if they do not exist.
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Build the database.
    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        populate_static_data(conn)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
