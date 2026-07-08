import argparse
import sqlite3
from datetime import date


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Basic company table (minimal for this scenario)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );
        """
    )

    # Table holding dividend declarations
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            declaration_date TEXT NOT NULL,   -- ISO format YYYY-MM-DD
            dividend_per_share REAL NOT NULL, -- In USD
            payable_date TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    # Table capturing the number of registered holders at various dates
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shareholder_stats (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            snapshot_date TEXT NOT NULL,      -- ISO format YYYY-MM-DD
            registered_holders INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert a single company for this synthetic scenario
    cur.execute("INSERT OR IGNORE INTO companies (id, name) VALUES (?, ?);", (1, "ExampleCo"))

    # Dividend declared on 2019-02-13 of $0.235 per share, payable 2019-03-15
    cur.execute(
        """
        INSERT OR IGNORE INTO dividends (id, company_id, declaration_date, dividend_per_share, payable_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        (1, 1, "2019-02-13", 0.235, "2019-03-15")
    )

    # Approximate number of registered holders as of 2019-02-13
    cur.execute(
        """
        INSERT OR IGNORE INTO shareholder_stats (id, company_id, snapshot_date, registered_holders)
        VALUES (?, ?, ?, ?);
        """,
        (1, 1, "2019-02-13", 10000)
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the dividend scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    # Create/connect to the database file
    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
