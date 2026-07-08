import argparse
import sqlite3
import os

"""
Synthetic database generator for the financial scenario.
This minimal version only creates the entries strictly necessary to
compute the requested percentage for the 2009 fiscal year.

Structure created:
    Table: financials
        year INTEGER
        metric TEXT            -- e.g. "non_interest_revenue"
        value REAL             -- numeric value in millions of dollars
        PRIMARY KEY (year, metric)

Two rows are inserted for 2009:
    (2009, "non_interest_revenue", 14703)
    (2009, "total_revenues_net_of_interest_expense", 15135)

The script can be executed directly:
    python synthetic_db_generator.py --output synthetic_finance.db
"""

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database file to create.")
    args = parser.parse_args()

    # Remove existing db if exists so the script is idempotent
    if os.path.exists(args.output):
        os.remove(args.output)

    # Connect and create schema
    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE financials (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the minimal rows required for the task
    rows = [
        (2009, "non_interest_revenue", 14703.0),
        (2009, "total_revenues_net_of_interest_expense", 15135.0),
    ]
    cur.executemany("INSERT INTO financials (year, metric, value) VALUES (?, ?, ?);", rows)

    conn.commit()
    conn.close()
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
