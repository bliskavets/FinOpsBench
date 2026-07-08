import sqlite3
import argparse
import os

"""
This script builds a minimal SQLite database that contains the information
necessary to answer the question:
    "What percentage of total loans receivable gross in 2016 were loans backed by commercial real estate?"

A single table `loans_receivable` is created.  Each row represents one loan
category for a given fiscal year and stores the amount in millions of dollars.
Only the data points that are necessary for the calculation are inserted, along
with a few additional categories for realism.
"""

def build_database(db_path: str):
    # Start fresh every time so repeated invocations don't accumulate data
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE loans_receivable (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions REAL NOT NULL           -- stored in $ millions
        );
        """
    )

    # Insert data for 2016 ---------------------------------------------------
    data_2016 = [
        ("corporate loans", 2016, 24837),
        ("loans to private wealth management clients", 2016, 13828),
        ("loans backed by commercial real estate", 2016, 4761),
        ("loans backed by residential real estate", 2016, 3865),
        ("other loans", 2016, 2890),
        ("total loans receivable gross", 2016, 50181),
    ]

    # Also add the same categories for 2015 so the DB looks realistic
    data_2015 = [
        ("corporate loans", 2015, 20740),
        ("loans to private wealth management clients", 2015, 13961),
        ("loans backed by commercial real estate", 2015, 5271),
        ("loans backed by residential real estate", 2015, 2316),
        ("other loans", 2015, 3533),
        ("total loans receivable gross", 2015, 45821),
    ]

    cur.executemany(
        "INSERT INTO loans_receivable (category, fiscal_year, amount_millions) VALUES (?,?,?);",
        data_2016 + data_2015,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic finance DB generator")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
