import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains exactly the
information required to answer the question:

    "What is the aggregate, inclusive of current maturities, of total
     long-term debt 2013 KMP (after the implementation of ASU-2009-17),
     in millions?"

The calculation requires two numbers:
  1. total long-term debt 2013 KMP        – 10 282.8
  2. current maturities of long-term debt –  1 263.3

Storing these values in a table called `debts` is sufficient.  Additional
complexity will be introduced in the *augmented* generator at a later stage.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS debts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL UNIQUE,
    amount_millions REAL NOT NULL
);
"""

DATA = [
    # label                                         amount (in millions)
    ("total long-term debt 2013 kmp",                10282.8),
    ("current maturities of long-term debt 2013",     1263.3),
]


def build_database(db_path: str) -> None:
    # Remove existing DB so that repeated runs start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Insert data
    cur.executemany(
        "INSERT INTO debts (label, amount_millions) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
