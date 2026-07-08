import argparse
import sqlite3
import os


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the financial scenario."""
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS balance_sheet_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the specific rows needed for the task."""
    cursor = conn.cursor()

    # Data derived from the scenario table
    rows = [
        ("short-term borrowings", 2014, 107.2),
        ("short-term borrowings", 2013, 179.1),
    ]

    cursor.executemany(
        "INSERT INTO balance_sheet_data (item, year, amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    # Remove old DB if exists to ensure idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    # Create and populate DB
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
