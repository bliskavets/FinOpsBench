import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains the information needed to
compute the share of non-cash expense (depreciation) in total operating
expenses for the year 2014.

Schema
======
Table: operating_expenses
    id                INTEGER PRIMARY KEY AUTOINCREMENT
    category          TEXT               -- e.g. "depreciation", "total"
    year              INTEGER            -- fiscal year, e.g. 2014
    amount_millions   REAL               -- dollar amount in millions

Only the rows necessary to answer the question are inserted, but a couple of
extra rows for 2013 are also provided to make the table look slightly more
realistic.
"""

def create_db(path: str):
    # Remove existing db if any (to allow re-runs)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE operating_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert the relevant rows
    rows = [
        # 2014 figures (needed for the answer)
        ("depreciation", 2014, 1904),     # Non-cash expense
        ("total",        2014, 15235),
        # Some 2013 figures (not strictly required, but add a touch of realism)
        ("depreciation", 2013, 1777),
        ("total",        2013, 14517),
    ]

    cur.executemany(
        "INSERT INTO operating_expenses (category, year, amount_millions) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
