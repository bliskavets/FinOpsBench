import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the tables needed for the scenario."""
    cur = conn.cursor()

    # Drop the table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS investment_values;")

    # Table to keep yearly value of a $100 investment made 12/31/2005
    cur.execute(
        """
        CREATE TABLE investment_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL,
            UNIQUE(entity, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows required to answer the question."""
    cur = conn.cursor()

    # Values reproduced from the scenario table for a $100 investment
    masco_values = {
        2005: 100.00,  # starting reference
        2006: 101.79,
        2007: 76.74,
        2008: 42.81,
        2009: 54.89,
        2010: 51.51,
    }

    for year, val in masco_values.items():
        cur.execute(
            "INSERT OR IGNORE INTO investment_values (entity, year, value) VALUES (?, ?, ?);",
            ("Masco", year, val),
        )

    # Optionally populate indices' data (not strictly needed to answer the question but realistic)
    sp500_values = {
        2005: 100.00,
        2006: 115.61,
        2007: 121.95,
        2008: 77.38,
        2009: 97.44,
        2010: 111.89,
    }
    for year, val in sp500_values.items():
        cur.execute(
            "INSERT OR IGNORE INTO investment_values (entity, year, value) VALUES (?, ?, ?);",
            ("S&P 500 Index", year, val),
        )

    sp_industrials_values = {
        2005: 100.00,
        2006: 113.16,
        2007: 126.72,
        2008: 76.79,
        2009: 92.30,
        2010: 116.64,
    }
    for year, val in sp_industrials_values.items():
        cur.execute(
            "INSERT OR IGNORE INTO investment_values (entity, year, value) VALUES (?, ?, ?);",
            ("S&P Industrials Index", year, val),
        )

    sp_consumer_values = {
        2005: 100.00,
        2006: 106.16,
        2007: 84.50,
        2008: 56.13,
        2009: 76.51,
        2010: 99.87,
    }
    for year, val in sp_consumer_values.items():
        cur.execute(
            "INSERT OR IGNORE INTO investment_values (entity, year, value) VALUES (?, ?, ?);",
            ("S&P Consumer Durables & Apparel Index", year, val),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = create_connection(str(db_path))
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
