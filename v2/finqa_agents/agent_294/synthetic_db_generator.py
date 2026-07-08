import argparse
import sqlite3
import os
from datetime import datetime


def create_connection(db_path: str):
    """Create a SQLite connection (and the file if it does not yet exist)."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def build_schema(conn: sqlite3.Connection):
    """Create tables required for the scenario."""
    cur = conn.cursor()

    # Table storing year-end inventory balances under various valuation methods
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,          -- fiscal year that ended on fiscal_year_end
            fiscal_year_end TEXT NOT NULL,        -- date string YYYY-MM-DD
            valuation_method TEXT NOT NULL,       -- e.g. 'LIFO', 'FIFO'
            balance_net_thousands INTEGER NOT NULL  -- balance (net) in thousands of USD
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal data necessary to answer the question, plus a few distractors."""
    cur = conn.cursor()

    # Core data: LIFO net balances for FY 2015 and FY 2016 (values in thousands)
    lifo_data = [
        # fiscal_year, fiscal_year_end, valuation_method, balance
        (2015, "2016-01-02", "LIFO", 4_174_768),  # January 2, 2016 represents FY 2015 year-end
        (2016, "2016-12-31", "LIFO", 4_325_868),  # December 31, 2016 year-end
    ]

    # Additional, irrelevant rows to increase complexity (not required to answer)
    extra_rows = [
        (2015, "2016-01-02", "FIFO", 4_009_641),
        (2016, "2016-12-31", "FIFO", 4_120_030),
        (2014, "2015-01-03", "LIFO", 4_085_000),
        (2014, "2015-01-03", "FIFO", 3_950_000),
    ]

    cur.executemany(
        """INSERT INTO inventory_balances (fiscal_year, fiscal_year_end, valuation_method, balance_net_thousands)
            VALUES (?, ?, ?, ?);""",
        lifo_data + extra_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for inventory scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    # Remove existing file to start fresh (helpful during iterative runs)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
