import sqlite3
import argparse
import os

"""
This script creates a lightweight SQLite database that contains just enough
information to answer the question:
    "Considering the year 2014, how bigger were the number of dollars received
     from sales generated from Firth Rixson in comparison with Tital?"

The relevant pieces of information are the 2014 sales figures for two
companies: Firth Rixson and Tital.

Schema
------
company_sales
    company_name TEXT   -- name of the acquired company
    year         INTEGER-- fiscal year of the reported sales number
    sales        REAL   -- sales (in millions, USD)

Only the rows strictly necessary for solving the task are inserted.
"""

def build_database(path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_sales (
            company_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            sales REAL NOT NULL,
            PRIMARY KEY (company_name, year)
        )
        """
    )

    # Insert the required rows
    sales_data = [
        ("Firth Rixson", 2014, 970.0),
        ("Tital", 2014, 100.0),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO company_sales (company_name, year, sales) VALUES (?,?,?)",
        sales_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()