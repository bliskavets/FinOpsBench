import argparse
import sqlite3
from datetime import date

"""
This script builds a very small SQLite database that contains exactly the bits of
information required to reproduce the numerical reasoning present in
initial_solution.py:

1.  The LOW trading price for the company during the quarter ended
    December 31 2004.
2.  The closing price on 18 March 2005.

The schema purposefully mirrors how such information would typically be stored
inside a financial-markets warehouse:

Table 1: quarterly_prices
    id              INTEGER PRIMARY KEY
    fiscal_year     INTEGER
    fiscal_quarter  TEXT            -- e.g. "Q4" or "quarter ended december 31"
    high_price      REAL            -- end-of-period high price
    low_price       REAL            -- end-of-period low price

Table 2: daily_closing_prices
    id              INTEGER PRIMARY KEY
    trade_date      TEXT (ISO-8601 YYYY-MM-DD)
    close_price     REAL

Only the rows that are strictly necessary to answer the target question are
inserted, but the schema is generic enough so that extra quarters / dates could
be added later when the environment gets augmented.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if exists – easier for repeated local executions.
    cur.execute("DROP TABLE IF EXISTS quarterly_prices")
    cur.execute("DROP TABLE IF EXISTS daily_closing_prices")

    cur.execute(
        """
        CREATE TABLE quarterly_prices (
            id INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL,
            fiscal_quarter TEXT NOT NULL,
            high_price REAL NOT NULL,
            low_price REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE daily_closing_prices (
            id INTEGER PRIMARY KEY,
            trade_date TEXT NOT NULL,
            close_price REAL NOT NULL
        )
        """
    )
    conn.commit()


def insert_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the four quarters of 2004. We only truly *need* Q4 low 15.19, but
    # having the full set makes the DB look more realistic and prevents an
    # obvious shortcut when the environment is later augmented.
    quarters_2004 = [
        (2004, "Q1", 13.12, 9.89),
        (2004, "Q2", 16.00, 11.13),
        (2004, "Q3", 15.85, 13.10),
        (2004, "Q4", 18.75, 15.19),  # <-- the row of interest
    ]
    cur.executemany(
        "INSERT INTO quarterly_prices (fiscal_year, fiscal_quarter, high_price, low_price) VALUES (?,?,?,?)",
        quarters_2004,
    )

    # Insert the closing price for 18 March 2005 that is mentioned in the report
    # narrative.
    cur.execute(
        "INSERT INTO daily_closing_prices (trade_date, close_price) VALUES (?,?)",
        (date(2005, 3, 18).isoformat(), 18.79),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be written")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_core_data(conn)
        print(f"Synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
