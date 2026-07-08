import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the financial scenario.
Creates a minimal SQLite database that stores revenue figures for Illumina, Inc.
Only the data required to answer the question (revenue for 2005 and 2006) is
inserted at this stage.  Additional complexity will be introduced in the
augmented version.
"""


COMPANY_NAME = "Illumina, Inc."
REVENUE_DATA = [
    # year, revenue, net_loss
    (2006, 73501, -6234),
    (2005, 50583, -9965),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Basic company table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Income statement table storing yearly figures
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS income_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            revenue INTEGER,           -- stored in thousands USD for simplicity
            net_loss INTEGER,          -- stored in thousands USD
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the company (ignore if exists)
    cur.execute("INSERT OR IGNORE INTO companies (name) VALUES (?);", (COMPANY_NAME,))
    cur.execute("SELECT id FROM companies WHERE name = ?;", (COMPANY_NAME,))
    company_id = cur.fetchone()[0]

    # Insert income statement rows
    for year, revenue, net_loss in REVENUE_DATA:
        cur.execute(
            """
            INSERT OR REPLACE INTO income_statements (company_id, fiscal_year, revenue, net_loss)
            VALUES (?, ?, ?, ?);
            """,
            (company_id, year, revenue, net_loss),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    # Remove existing DB at path if it exists to ensure deterministic behaviour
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
