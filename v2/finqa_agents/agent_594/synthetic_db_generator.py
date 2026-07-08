import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create tables required for the synthetic financial database."""
    cur = conn.cursor()

    # Table to store different financial metrics by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal data necessary to answer the target question."""
    cur = conn.cursor()

    # Data derived from the scenario table
    data = [
        ("total operating revenues", 2014, 23988),
        ("total operating revenues", 2013, 21963),
        # The row below is not strictly needed for the basic environment, but included for completeness
        ("total operating revenues", 2012, 20926),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (metric, year, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main(db_path: str):
    conn = create_connection(db_path)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic financial SQLite database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created."
    )
    args = parser.parse_args()

    main(args.output)
