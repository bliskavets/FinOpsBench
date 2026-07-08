import argparse
import sqlite3
import os
import sys


def create_connection(db_path: str):
    """Create a SQLite connection (and the file if it does not yet exist)."""
    try:
        conn = sqlite3.connect(db_path)
        return conn
    except sqlite3.Error as e:
        print(f"Unable to connect to SQLite database: {e}", file=sys.stderr)
        sys.exit(1)


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""
    cursor = conn.cursor()

    # Metric values (e.g., DSO) stored by year
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name   TEXT NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            value         REAL    NOT NULL,
            UNIQUE(metric_name, fiscal_year)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that are strictly required to answer the question.

    We only insert Days of Sales Outstanding (DSO) values for 2014 and 2015
    because the question concerns the percentage change between these two
    years. Additional rows may be added in the augmented version later on.
    """
    cursor = conn.cursor()

    metrics = [
        ("DSO", 2015, 48),  # days of sales outstanding for fiscal 2015
        ("DSO", 2014, 42),  # days of sales outstanding for fiscal 2014
    ]

    cursor.executemany(
        """
        INSERT OR REPLACE INTO financial_metrics (metric_name, fiscal_year, value)
        VALUES (?, ?, ?);
        """,
        metrics,
    )
    conn.commit()


def main(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = create_connection(db_path)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database with the minimal structure needed to answer the DSO question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be stored.")
    args = parser.parse_args()

    main(args.output)
