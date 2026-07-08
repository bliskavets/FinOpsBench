import argparse
import sqlite3
from datetime import datetime, timedelta
import random

"""
This script generates a **minimal** SQLite database that contains all the information
needed to solve the task, while still leaving room for future augmentation.

Schema
------
1. companies
   - id INTEGER PRIMARY KEY
   - symbol TEXT UNIQUE NOT NULL
   - name TEXT

2. stock_prices
   - id INTEGER PRIMARY KEY
   - company_id INTEGER REFERENCES companies(id)
   - date TEXT  -- ISO-8601 YYYY-MM-DD
   - closing_price REAL

3. holders_records
   - id INTEGER PRIMARY KEY
   - company_id INTEGER REFERENCES companies(id)
   - date TEXT  -- ISO-8601
   - holders_count INTEGER

Only one company (symbol "MKTX") is required to answer the current question, but a few
additional rows of random/irrelevant data are inserted to avoid trivial solutions for
future agentic models.
"""


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY,
            symbol TEXT UNIQUE NOT NULL,
            name TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_prices (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            closing_price REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS holders_records (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            holders_count INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    conn.commit()


def insert_core_data(conn: sqlite3.Connection):
    """Insert the data strictly necessary for the present task."""
    cur = conn.cursor()

    # Insert the company row
    cur.execute(
        "INSERT OR IGNORE INTO companies (symbol, name) VALUES (?, ?)",
        ("MKTX", "MarketAxess Holdings Inc.")
    )
    conn.commit()

    cur.execute("SELECT id FROM companies WHERE symbol = ?", ("MKTX",))
    company_id = cur.fetchone()[0]

    # Essential rows (date of interest: 2015-02-20)
    cur.execute(
        "INSERT INTO stock_prices (company_id, date, closing_price) VALUES (?, ?, ?)",
        (company_id, "2015-02-20", 78.97)
    )
    cur.execute(
        "INSERT INTO holders_records (company_id, date, holders_count) VALUES (?, ?, ?)",
        (company_id, "2015-02-20", 28)
    )

    conn.commit()


def insert_distractor_data(conn: sqlite3.Connection):
    """Add additional rows that are NOT required to answer the current question.
    This increases the difficulty for an agent that would try to scan the DB
    directly instead of using high-level tools.
    """
    cur = conn.cursor()

    # A second fake company
    cur.execute(
        "INSERT OR IGNORE INTO companies (symbol, name) VALUES (?, ?)",
        ("FAKE", "Fictitious Analytics & Knowledge Enterprises")
    )
    conn.commit()
    cur.execute("SELECT id FROM companies WHERE symbol = ?", ("FAKE",))
    fake_id = cur.fetchone()[0]

    # Generate some random price & holder data for both companies across multiple dates
    random.seed(42)
    for company_id in (1, fake_id):
        start_date = datetime(2014, 1, 1)
        for i in range(90):  # roughly one quarter of daily entries
            day = start_date + timedelta(days=i)
            price = round(random.uniform(30, 100), 2)
            holders = random.randint(10, 100)

            cur.execute(
                "INSERT INTO stock_prices (company_id, date, closing_price) VALUES (?, ?, ?)",
                (company_id, day.strftime("%Y-%m-%d"), price)
            )
            cur.execute(
                "INSERT INTO holders_records (company_id, date, holders_count) VALUES (?, ?, ?)",
                (company_id, day.strftime("%Y-%m-%d"), holders)
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file path")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    try:
        build_schema(conn)
        insert_core_data(conn)
        insert_distractor_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
