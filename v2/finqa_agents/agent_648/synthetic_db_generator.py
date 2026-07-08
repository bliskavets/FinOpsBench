import argparse
import sqlite3
import os
from datetime import datetime

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Basic table to store companies (only what is needed at this stage).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        );
        """
    )

    # Table capturing equity investments that the reporting company made.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_investments (
            investment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            stake_percent REAL    NOT NULL,   -- e.g. 26 for 26%
            price_million REAL    NOT NULL,   -- purchase price in millions of USD
            purchase_date TEXT    NOT NULL,   -- ISO‐8601 date string
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the minimum set of rows required to answer the question."""
    cur = conn.cursor()
    # Insert the target company. If it already exists (re‐run protection) ignore.
    cur.execute(
        "INSERT OR IGNORE INTO companies(name) VALUES (?);",
        ("UTI Asset Management Company and affiliate",),
    )
    # Fetch company_id just inserted / existing.
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", ("UTI Asset Management Company and affiliate",))
    company_id = cur.fetchone()[0]

    # Insert the relevant investment row (use INSERT OR IGNORE to avoid duplicates on re‐run).
    cur.execute(
        """
        INSERT OR IGNORE INTO equity_investments(company_id, stake_percent, price_million, purchase_date)
        VALUES (?,?,?,?);
        """,
        (company_id, 26.0, 142.4, "2010-01-20"),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB needed for the exercise.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Remove existing DB so that script is idempotent and produces fresh data every run.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
