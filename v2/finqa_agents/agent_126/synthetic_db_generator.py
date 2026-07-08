import argparse
import sqlite3
import os

"""
Synthetic DB Generator
---------------------
Creates a small SQLite database that contains just enough information to
answer the question:
    "What is the total outstanding number of shares that received dividends in 2016 (in millions)?"

For the initial (non-augmented) phase we only need a single table that keeps,
for every year, the total amount of dividends paid (in billions of USD) and
the corresponding dividend per share (in USD).
The outstanding shares can be derived later by the tools / correct plan as:
    outstanding_shares = total_dividends_billion * 1_000_000_000 / dividend_per_share
The value can then be converted to millions of shares.

Table created
-------------
DIVIDENDS
    company               TEXT
    year                  INTEGER
    total_dividend_billion REAL   -- e.g. 2.0 (for $2.0 billion)
    per_share_dividend     REAL   -- e.g. 6.77 (for $6.77 per share)

A few rows for noise / realism are added, but only one row is really needed to
answer the question (company = "ACME", year = 2016).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            total_dividend_billion REAL NOT NULL,
            per_share_dividend REAL NOT NULL,
            PRIMARY KEY (company, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        ("ACME", 2014, 1.8, 5.49),
        ("ACME", 2015, 1.9, 6.15),
        ("ACME", 2016, 2.0, 6.77),  # <- the row that matters for the question
        # a couple of distractor rows for another company
        ("Globex", 2016, 4.1, 2.05),
        ("Globex", 2017, 4.5, 2.25),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO dividends (company, year, total_dividend_billion, per_share_dividend) VALUES (?, ?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to output sqlite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Remove existing db if present to guarantee idempotency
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