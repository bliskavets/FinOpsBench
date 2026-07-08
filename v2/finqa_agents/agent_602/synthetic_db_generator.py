import argparse
import sqlite3
import os

"""
Synthetic DB Generator for JPMorgan derivative credit risk scenario.
Creates a tiny SQLite database that contains only the information
needed to answer the question:
    "What was the maximum amount of credit risk booked in the last four years, in billions?"

The database design purposefully keeps only the relevant figures but still
requires a small SQL computation (MAX) later through tools.
Structure
---------
Table: derivative_credit_risk
    year                INTEGER PRIMARY KEY
    carrying_millions   INTEGER  -- credit risk (carrying value) booked, in millions

Data loaded (fabricated from the narrative – matches the table that
appears in the annual report snippet):
    2010 : 80481
    2009 : 80210
    2008 : 69219
    2007 : 60125

All values are expressed in millions, consistent with the source table.
"""


def create_database(path: str):
    # Remove existing database if present to ensure idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE derivative_credit_risk (
            year INTEGER PRIMARY KEY,
            carrying_millions INTEGER NOT NULL
        );
        """
    )

    # Insert synthetic rows
    credit_risk_rows = [
        (2010, 80481),
        (2009, 80210),
        (2008, 69219),
        (2007, 60125),
    ]
    cur.executemany(
        "INSERT INTO derivative_credit_risk (year, carrying_millions) VALUES (?, ?);",
        credit_risk_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for derivative credit risk scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()