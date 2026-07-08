import argparse
import sqlite3
from pathlib import Path

"""
This script creates a tiny synthetic SQLite database that contains just enough
information to answer the question: "What is the working capital turnover in
2015?"

Schema
------
1. income_statement
   - year INTEGER PRIMARY KEY
   - revenue INTEGER   -- in millions USD
   - operating_income INTEGER
   - operating_margin REAL  -- percentage value, e.g., 20.3 for 20.3%

2. balance_sheet
   - year INTEGER PRIMARY KEY
   - working_capital INTEGER  -- in millions USD

Only the rows for years 2013-2015 are required to compute the answer, so we
insert exactly those.

The script is intentionally simple; additional complexity will be introduced
in the augmented version.
"""

def create_tables(con: sqlite3.Connection):
    cur = con.cursor()
    # Drop if they already exist (idempotency for re-runs)
    cur.execute("DROP TABLE IF EXISTS income_statement")
    cur.execute("DROP TABLE IF EXISTS balance_sheet")

    cur.execute(
        """CREATE TABLE income_statement(
                year INTEGER PRIMARY KEY,
                revenue INTEGER,          -- millions USD
                operating_income INTEGER,
                operating_margin REAL     -- percent
        )"""
    )

    cur.execute(
        """CREATE TABLE balance_sheet(
                year INTEGER PRIMARY KEY,
                working_capital INTEGER   -- millions USD
        )"""
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert income statement data (values taken from the scenario's table)
    income_rows = [
        (2013, 7789, 1540, 19.8),
        (2014, 7834, 1648, 21.0),
        (2015, 7426, 1506, 20.3),
    ]
    cur.executemany(
        "INSERT INTO income_statement(year, revenue, operating_income, operating_margin) VALUES (?,?,?,?)",
        income_rows,
    )

    # Insert balance sheet data (working capital figures from scenario text)
    balance_rows = [
        (2013, None),  # not provided, store NULL
        (2014, 809),
        (2015, 886),
    ]
    cur.executemany(
        "INSERT INTO balance_sheet(year, working_capital) VALUES (?,?)",
        balance_rows,
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created"
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()

    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file if it does not exist)
    con = sqlite3.connect(str(db_path))

    try:
        create_tables(con)
        populate_data(con)
        print(f"Synthetic database created at {db_path}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
