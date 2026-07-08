import sqlite3
import argparse
import os

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script builds the minimal SQLite schema required to answer the
question:
    "The total rent for leases in the fiscal years ended March 31, 2008 , 2007 and 2006 is what percent of the entire future minimum lease payments?"

Schema
======
1. rent_expense  (year INTEGER PRIMARY KEY, amount_million REAL)
   – Stores the rent expense for individual fiscal years (amounts are in millions of dollars).

2. future_minimum_lease  (id INTEGER PRIMARY KEY, description TEXT, amount_million REAL)
   – Holds the aggregate future minimum lease payments (amount in millions of dollars).

Data
====
• rent_expense
    2008 → 2.2
    2007 → 1.6
    2006 → 1.3

• future_minimum_lease
    row 1 → "total future minimum lease payments" → 7.754

With these two tables, the tools (to be implemented in a later step) can
compute:
    percentage = (2.2 + 1.6 + 1.3) / 7.754 ≈ 0.6577 → 66%
"""

def build_database(path: str):
    # Delete existing DB if it exists (fresh build every time)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE rent_expense (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE future_minimum_lease (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount_million REAL NOT NULL
        );
        """
    )

    # Insert data for rent_expense (amounts in millions)
    rent_data = [
        (2008, 2.2),
        (2007, 1.6),
        (2006, 1.3),
    ]
    cur.executemany("INSERT INTO rent_expense(year, amount_million) VALUES(?, ?);", rent_data)

    # Insert data for future_minimum_lease
    cur.execute(
        "INSERT INTO future_minimum_lease(description, amount_million) VALUES(?, ?);",
        ("total future minimum lease payments", 7.754),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output path for the SQLite database file")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()