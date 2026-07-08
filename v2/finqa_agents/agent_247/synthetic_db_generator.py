import argparse
import sqlite3

"""Synthetic database generator for the financial scenario.
This generator creates the minimal schema required to answer the question:
"By what percent did the risk-free interest rate increase between 2004 and 2006?"

Schema
------
interest_rates
    year  INTEGER PRIMARY KEY
    rate  REAL            -- risk-free interest rate expressed in percent (e.g., 4.60 for 4.60%)

The data inserted mirrors the figures present in the scenario table.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_rates (
            year  INTEGER PRIMARY KEY,
            rate  REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the risk-free interest rates for 2004-2006."""
    data = [
        (2004, 3.02),
        (2005, 4.19),
        (2006, 4.60),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO interest_rates (year, rate) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()