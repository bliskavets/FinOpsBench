import argparse
import os
import sqlite3
from datetime import datetime


def create_connection(db_path: str):
    """Create a database connection to a SQLite database."""
    if os.path.exists(db_path):
        os.remove(db_path)  # start from scratch every time to keep things deterministic
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Simple schema sufficient for the task
    cur.execute(
        """
        CREATE TABLE stock_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            price_date TEXT NOT NULL,  -- stored as ISO date string YYYY-MM-DD
            cumulative_value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required to answer the question."""
    data = [
        ("Global Payments", "2012-05-31", 100.00),
        ("Global Payments", "2015-05-31", 246.72),
        # extra rows can be added later in augmented generator
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO stock_prices (company, price_date, cumulative_value)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
