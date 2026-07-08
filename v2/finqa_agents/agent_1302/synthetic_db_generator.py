import argparse
import os
import sqlite3
from typing import List, Tuple


def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection to the database file."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    # Remove existing DB so that the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_tables(conn: sqlite3.Connection):
    """Create the tables required for the scenario."""
    cur = conn.cursor()

    # A single table capturing percentage-point changes in cost categories between fiscal periods
    cur.execute(
        """
        CREATE TABLE subscription_cost_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cost_category TEXT NOT NULL UNIQUE,
            change_2014_2013 REAL,  -- stored as percentage points (can be fractional)
            change_2013_2012 REAL   -- stored as percentage points (can be fractional)
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Insert synthetic rows that mirror the scenario data."""
    data: List[Tuple[str, float, float]] = [
        ("data center cost", 10.0, 11.0),
        ("compensation cost and related benefits", 4.0, 5.0),
        ("depreciation expense", 3.0, 3.0),
        ("royalty cost", 3.0, 4.0),
        # The original markdown table contains some non-percentage placeholders; we include them verbatim
        ("amortization of purchased intangibles", 2014.0, 4.0),
        ("various individually insignificant items", 1.0, 2014.0),
        ("total change", 21.0, 27.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO subscription_cost_changes (cost_category, change_2014_2013, change_2013_2012)
            VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the subscription cost scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
