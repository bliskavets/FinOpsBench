import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
-------------------------
This script creates a *minimal* SQLite database that is just sufficient to
answer the question:
    "What is the percent of the securities due in one year or less to the total balance?"

Schema
------
Table: marketable_securities
    id           INTEGER PRIMARY KEY AUTOINCREMENT
    report_date  TEXT    -- e.g. "2007-12-31"
    category     TEXT    -- e.g. "due in one year or less"
    amount       REAL    -- value in millions USD

Only the rows required for the 2007-12-31 disclosure are inserted.  Additional
rows (different dates, categories) will be added in later *augmented* version.
"""

def create_connection(db_path: Path):
    """Create a sqlite connection (file will be created if it does not exist)."""
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the single table needed for the base environment."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS marketable_securities (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date  TEXT NOT NULL,
            category     TEXT NOT NULL,
            amount       REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_base_rows(conn: sqlite3.Connection):
    """Insert the minimal rows required for the 2007-12-31 snapshot."""
    rows = [
        ("2007-12-31", "due in one year or less", 231.0),
        ("2007-12-31", "due after one year through three years", 545.0),
        ("2007-12-31", "due after three years through five years", 221.0),
        ("2007-12-31", "due after five years", 62.0),
        # We deliberately store the reported total explicitly even though it
        # could be derived; this mirrors the disclosure and allows alternate
        # reasoning paths.
        ("2007-12-31", "total marketable securities", 1059.0),
    ]
    conn.executemany(
        "INSERT INTO marketable_securities (report_date, category, amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the base environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite file to create")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start from a clean slate each time

    conn = create_connection(db_path)
    try:
        create_schema(conn)
        insert_base_rows(conn)
        print(f"Synthetic database created at: {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()