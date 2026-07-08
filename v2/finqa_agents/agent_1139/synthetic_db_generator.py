import argparse
import sqlite3
from datetime import date

"""Synthetic database generator for the basic environment.
This script creates a minimal SQLite database that contains exactly
those pieces of structured information required to answer the question:
    "What is the net change in interest rate instruments from 2017 to 2018?"

Schema (very simple):
    table: instrument_var
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        instrument_type TEXT    -- e.g. "interest rate instruments"
        report_date     TEXT    -- ISO formatted date string of fiscal year-end (YYYY-MM-DD)
        fair_value_mv   REAL    -- Fair value impact (in millions)

Only two rows are strictly necessary for the task (interest rate instruments for 2017 & 2018),
but we also add several distraction rows for other instrument types so that later
steps can choose to keep or prune them.
"""

def create_connection(db_path: str):
    """Create a database connection (and the file itself)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def create_schema(conn: sqlite3.Connection):
    """Create the table schema necessary for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS instrument_var (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_type TEXT NOT NULL,
            report_date TEXT NOT NULL,
            fair_value_mv REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal data set required (plus some extra rows for realism)."""
    data_rows = [
        # Core rows needed to answer the question
        ("interest rate instruments", "2018-05-27", 33.2),
        ("interest rate instruments", "2017-05-28", 25.1),
        # Additional rows (not strictly needed for step 2 but add realism)
        ("foreign currency instruments", "2018-05-27", 21.3),
        ("foreign currency instruments", "2017-05-28", 24.6),
        ("commodity instruments", "2018-05-27", 1.9),
        ("commodity instruments", "2017-05-28", 3.2),
        ("equity instruments", "2018-05-27", 2.0),
        ("equity instruments", "2017-05-28", 1.3),
    ]

    conn.executemany(
        """
        INSERT INTO instrument_var (instrument_type, report_date, fair_value_mv)
        VALUES (?, ?, ?);
        """,
        data_rows,
    )
    conn.commit()


def generate_database(db_path: str):
    conn = create_connection(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
