import argparse
import os
import sqlite3
from datetime import datetime


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Yearly summary of repurchases
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_summary_yearly (
            year INTEGER PRIMARY KEY,
            total_shares INTEGER NOT NULL
        );
        """
    )

    # Monthly detail of repurchases (one row per month)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_monthly (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL, -- 1-12
            shares INTEGER NOT NULL,
            UNIQUE(year, month)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal data necessary for the current QA task."""

    cur = conn.cursor()

    # Insert yearly total for 2014
    cur.execute(
        """INSERT OR REPLACE INTO repurchase_summary_yearly (year, total_shares)
               VALUES (?, ?);""",
        (2014, 33_035_204),
    )

    # Insert Q4-2014 monthly breakdown
    monthly_data = [
        (2014, 10, 3_087_549),  # Oct 2014
        (2014, 11, 1_877_330),  # Nov 2014
        (2014, 12, 2_787_108),  # Dec 2014
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO repurchase_monthly (year, month, shares)
               VALUES (?, ?, ?);""",
        monthly_data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be stored",
    )
    args = parser.parse_args()

    # Remove existing DB if present to guarantee idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
