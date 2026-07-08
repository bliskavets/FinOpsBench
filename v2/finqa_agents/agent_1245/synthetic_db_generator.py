import argparse
import sqlite3

"""
Synthetic Database Generator for the contractual-obligations scenario.

This script creates a very small SQLite database that contains just enough
information to answer the question:
    "What percent of contractual obligations are due in less than 1 year?"

Schema (minimal version):
    contractual_obligations
        id                         INTEGER PRIMARY KEY
        category                   TEXT      -- e.g. short-term debt, operating leases, total contractual obligations
        total                      REAL
        less_than_1_year           REAL
        one_to_three_years         REAL
        four_to_five_years         REAL
        after_five_years           REAL

Only the aggregate row "total contractual obligations" is strictly necessary to
compute the requested percentage, but we also insert the three detailed rows
from the 10-K excerpt so the table resembles the original disclosure.  No other
tables are created in this minimal version.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            total REAL NOT NULL,
            less_than_1_year REAL NOT NULL,
            one_to_three_years REAL,
            four_to_five_years REAL,
            after_five_years REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        # category,                 total,  <1y,   1-3y,  4-5y, after5y
        ("short-term debt",           156.7, 156.7, 2013.0, 2013.0, 2013.0),
        ("operating leases",           36.9,   8.3,   12.7,    7.3,    8.6),
        ("minimum purchase commitments", 25.0,  25.0, 2013.0, 2013.0, 2013.0),
        ("total contractual obligations", 218.6, 190.0,  12.7,    7.3,    8.6),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO contractual_obligations (
            category, total, less_than_1_year, one_to_three_years,
            four_to_five_years, after_five_years
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be created/overwritten.",
    )
    args = parser.parse_args()

    # Create a fresh database file
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
