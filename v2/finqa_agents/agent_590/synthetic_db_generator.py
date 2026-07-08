import argparse
import sqlite3
import os

"""
Synthetic Database Generator for Corporate Expense Scenario
This script builds a very small SQLite database that contains exactly the
information required to answer the question:
    "What was the percentage growth in the general and administrative expense
     from 2015 to 2016?"

Schema
------
Table: expenses
    id INTEGER PRIMARY KEY AUTOINCREMENT
    year INTEGER NOT NULL              -- e.g. 2015, 2016
    category TEXT NOT NULL             -- e.g. "general and administrative expense"
    amount REAL NOT NULL               -- stored as a negative number because it is an expense

Only two rows are inserted – one for 2015 and one for 2016 – because no other
data is necessary at this stage of the environment construction.
"""


def build_database(db_path: str):
    # Remove existing file to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single table
    cur.execute(
        """
        CREATE TABLE expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert the two required records.  Values are taken directly from the
    # scenario table:
    #   2016: -80.9 (millions)
    #   2015: -70.1 (millions)
    expenses_data = [
        (2015, "general and administrative expense", -70.1),
        (2016, "general and administrative expense", -80.9),
    ]

    cur.executemany(
        "INSERT INTO expenses (year, category, amount) VALUES (?, ?, ?);",
        expenses_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic_finance.db for corporate expense scenario",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
