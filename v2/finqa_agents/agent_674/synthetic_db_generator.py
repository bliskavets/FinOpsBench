import argparse
import sqlite3
import os

"""
This script creates a tiny SQLite database that only contains the
information strictly necessary to answer the question:
"What was the average effective income tax rate on continuing operations?"

It creates one table:
    effective_income_tax_rates(year INTEGER PRIMARY KEY, rate REAL)

and populates it with the rates for 2011 and 2012 taken from the scenario
(61 and 74 respectively).  The agent or the reference solution can later
query this table (through the provided abstraction tools) to compute the
average.
"""

def build_database(path: str):
    # Remove existing db if it exists to start fresh
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the minimal schema
    cur.execute(
        """
        CREATE TABLE effective_income_tax_rates (
            year INTEGER PRIMARY KEY,
            rate REAL -- stored as plain numeric value, e.g. 74 means 74%
        );
        """
    )

    # Populate with the two rows needed for the calculation
    data = [
        (2012, 74.0),
        (2011, 61.0)
    ]
    cur.executemany("INSERT INTO effective_income_tax_rates (year, rate) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
