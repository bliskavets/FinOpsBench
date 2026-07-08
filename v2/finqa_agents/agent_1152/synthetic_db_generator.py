import argparse
import sqlite3
import os

"""
This script creates a minimal synthetic SQLite database that contains
just enough information to allow calculation of the 2007 value of
"occupancy and facility costs together with depreciation expense".

Database: synthetic_finance.db (or the path supplied via --output)

Tables
------
1. expense_amounts
   Columns:
       category TEXT  -- e.g., "occupancy_facility_depreciation"
       year     INT   -- calendar year of the amount
       amount_mn REAL -- amount in millions of dollars

   For this task we store the 2008 amount (168.0).

2. expense_movements
   Columns:
       category TEXT  -- matches the category in expense_amounts
       year     INT   -- year **of the movement**, i.e., the year whose change vs. prior year this row describes
       increase_mn REAL  -- dollar increase (millions) from prior year to the given year
       increase_pct REAL -- percent increase with respect to the prior year (e.g., 12 for 12%)

   For this task we store the 2008 increase information: +18 mn, +12 %.

With these two tables a user can:
   • fetch the 2008 amount (168)
   • fetch the 2008 increase (+18 mn, +12 %)
   • re-compute the 2007 baseline as 18 /(12/100) = 150 mn.
"""

def create_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables if they exist so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS expense_amounts;")
    cur.execute("DROP TABLE IF EXISTS expense_movements;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE expense_amounts (
            category    TEXT NOT NULL,
            year        INTEGER NOT NULL,
            amount_mn   REAL NOT NULL,
            PRIMARY KEY (category, year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expense_movements (
            category      TEXT NOT NULL,
            year          INTEGER NOT NULL,
            increase_mn   REAL NOT NULL,
            increase_pct  REAL NOT NULL,
            PRIMARY KEY (category, year)
        );
        """
    )

    # Insert the synthetic rows relevant to the question
    category_key = "occupancy_facility_depreciation"

    # Known 2008 amount (computed as 2007 amount 150 + 18 increase = 168)
    cur.execute(
        "INSERT INTO expense_amounts (category, year, amount_mn) VALUES (?, ?, ?);",
        (category_key, 2008, 168.0),
    )

    # Movement information for 2008 vs 2007: +18 mn, +12 %
    cur.execute(
        "INSERT INTO expense_movements (category, year, increase_mn, increase_pct) VALUES (?, ?, ?, ?);",
        (category_key, 2008, 18.0, 12.0),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
