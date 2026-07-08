import argparse
import os
import sqlite3
from typing import List, Tuple


ALTERNATIVE_INVESTMENT_DATA: List[Tuple[int, str, float]] = [
    # (year, asset_class, amount_in_billions)
    (2017, "alternative investments", 162.0),
    (2016, "alternative investments", 149.0),
    (2015, "alternative investments", 145.0),
]


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assets_under_supervision (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            asset_class TEXT NOT NULL,
            amount_billion REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the synthetic records relevant to the task."""
    conn.executemany(
        """
        INSERT INTO assets_under_supervision (year, asset_class, amount_billion)
        VALUES (?, ?, ?)
        """,
        ALTERNATIVE_INVESTMENT_DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for alternative investments question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be stored.",
    )
    args = parser.parse_args()

    # Remove existing DB if it exists to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
