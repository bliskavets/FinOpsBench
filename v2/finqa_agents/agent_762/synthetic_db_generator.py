import argparse
import sqlite3
from datetime import datetime

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A single table is sufficient for the simple version of the environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of DATE NOT NULL,
            balance REAL NOT NULL,
            description TEXT
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert a few rows – only the two required for the 2015 growth calculation
    rows = [
        ("2015-01-01", 127.0, "Opening balance for 2015"),
        ("2015-12-31", 136.0, "Closing balance for 2015")
    ]
    cur.executemany(
        "INSERT INTO balances (as_of, balance, description) VALUES (?, ?, ?)", rows
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB with minimal data for the task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()