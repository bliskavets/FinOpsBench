import argparse
import sqlite3

"""Synthetic Database Generator (base version)
This script creates a very small SQLite database that contains only the
information strictly required to answer the current question:
    "What was the average cash flow from 2010 to 2012?"

The relevant information is the cash-flow figure (in millions of dollars)
for each of the three fiscal years 2010, 2011 and 2012.  We therefore create
one table – CashFlow – with a single row per year.

Future steps will extend this database, but for now we keep it minimal so
that the initial correct plan can be written and verified.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS CashFlow (
            year INTEGER PRIMARY KEY,
            cash_flow_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_base_data(conn: sqlite3.Connection):
    """Insert the cash-flow numbers exactly as they appear in the scenario."""
    data = [
        (2010, 534),   # $534 million
        (2011, 1001),  # $1,001 million
        (2012, 1225),  # $1,225 million
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO CashFlow (year, cash_flow_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Establish the SQLite connection and build the database.
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_base_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
