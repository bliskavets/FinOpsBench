import argparse
import os
import sqlite3
from pathlib import Path

"""
This script creates a very small SQLite database that contains exactly the
information required to solve the question:
    "In 2019 what was the percent of the net earnings to the net cash provided
    by operating activities?"

Two key financial metrics for fiscal year 2019 are stored in the table
`financial_metrics`:
    1. Net earnings (including earnings attributable to redeemable and
       non-controlling interests)
    2. Net cash provided by operating activities

Storing them in a proper relational form instead of a hard-coded constant will
make it possible to expose higher-level abstraction tools that query the
underlying database.
"""

DEFAULT_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create a connection to the SQLite database (and the file itself)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(db_path))


def create_tables(conn: sqlite3.Connection):
    """Create the schema needed for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name     TEXT NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required for the task."""
    data = [
        (
            "net earnings including earnings attributable to redeemable and noncontrolling interests as reported",
            2019,
            1786.2,
        ),
        (
            "net cash provided by operating activities",
            2019,
            2807.0,
        ),
    ]

    conn.executemany(
        """
        INSERT INTO financial_metrics (metric_name, fiscal_year, amount_millions)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic financial metrics SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created. Defaults to 'synthetic_finance.db' in the current directory.",
    )

    args = parser.parse_args()
    db_path = Path(args.output)

    # (Re)create the DB from scratch each time for determinism
    if db_path.exists():
        os.remove(db_path)

    conn = create_connection(db_path)
    try:
        create_tables(conn)
        populate_data(conn)
        print(f"Synthetic database successfully created at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
