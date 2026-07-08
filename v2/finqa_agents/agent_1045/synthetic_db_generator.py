import argparse
import os
import sqlite3

"""
synthetic_db_generator.py

This script creates a minimal SQLite database that stores the information
needed to compute the outstanding number of shares as of December 31, 2017.

Database schema
---------------
1. dividend_announcements
   - id                INTEGER PRIMARY KEY AUTOINCREMENT
   - announcement_date TEXT      -- ISO date string, e.g. "2018-02-14"
   - dividend_per_share REAL     -- dividend per share for the period (USD)
   - frequency         TEXT      -- e.g. "quarterly"

2. dividend_forecasts
   - id                           INTEGER PRIMARY KEY AUTOINCREMENT
   - forecast_period_description  TEXT  -- e.g. "next twelve months"
   - expected_total_dividends_mm  REAL  -- expected dividends, in millions USD
   - based_on_announcement_id     INTEGER REFERENCES dividend_announcements(id)

Only a single row is required in each table for the initial (non-augmented)
environment, holding the key figures of $0.21 per-share quarterly dividend and
$320.0 million total dividends expected over the next twelve months.
"""

def create_database(db_path: str):
    # Remove existing file to make the script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE dividend_announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            announcement_date TEXT,
            dividend_per_share REAL,
            frequency TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_forecasts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            forecast_period_description TEXT,
            expected_total_dividends_mm REAL,
            based_on_announcement_id INTEGER,
            FOREIGN KEY(based_on_announcement_id) REFERENCES dividend_announcements(id)
        );
        """
    )

    # Insert the core data required to answer the question
    # 1) Dividend announcement: $0.21 per share quarterly dividend announced 2018-02-14
    cur.execute(
        """INSERT INTO dividend_announcements (announcement_date, dividend_per_share, frequency)
               VALUES (?, ?, ?);""",
        ("2018-02-14", 0.21, "quarterly")
    )
    announcement_id = cur.lastrowid

    # 2) Forecast: $320.0 million total dividends expected over the next twelve months
    cur.execute(
        """INSERT INTO dividend_forecasts (forecast_period_description, expected_total_dividends_mm, based_on_announcement_id)
               VALUES (?, ?, ?);""",
        ("next twelve months", 320.0, announcement_id)
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
