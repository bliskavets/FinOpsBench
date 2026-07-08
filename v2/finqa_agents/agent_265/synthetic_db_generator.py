import argparse
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator for CDW Goodwill Example
----------------------------------------------------
This script creates an SQLite database that models goodwill balances for various
reportable segments.  Only the data that are strictly necessary to answer the
question are inserted, but additional benign rows are included so that the
schema looks realistic and is not trivially small.

Table: goodwill_balances
    segment TEXT            -- Name of the reporting segment (e.g., "public")
    balance_date TEXT       -- ISO-8601 date string (e.g., "2014-12-31")
    balance_millions REAL   -- Goodwill balance in millions of USD
    currency TEXT           -- Currency code; here always "USD" (noise column)

The key rows for the evaluation task are:
    ('public',        '2014-12-31',  911.3)
    ('consolidated',  '2014-12-31', 2217.6)

Some distractor rows for other segments / dates are also inserted so that an
agent has to pick the correct rows via the provided tools instead of relying on
there being only two rows in the entire table.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS goodwill_balances (
            segment TEXT NOT NULL,
            balance_date TEXT NOT NULL,
            balance_millions REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            PRIMARY KEY (segment, balance_date)
        );
        """
    )
    con.commit()


def seed_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Core rows (needed for the answer)
    core_rows = [
        ("corporate",      "2014-12-31", 1045.9, "USD"),
        ("small_business", "2014-12-31",  185.9, "USD"),
        ("public",         "2014-12-31",  911.3, "USD"),
        ("other",          "2014-12-31",   74.5, "USD"),
        ("consolidated",   "2014-12-31", 2217.6, "USD"),
    ]

    # Add a few irrelevant rows from other dates / segments to increase noise
    noise_rows = [
        ("corporate",      "2015-12-31", 1045.9, "USD"),
        ("public",         "2015-12-31",  911.3, "USD"),
        ("consolidated",   "2015-12-31", 2500.4, "USD"),
        ("canada",         "2014-12-31",  305.2, "USD"),
        ("uk",             "2014-12-31",  265.4, "USD"),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO goodwill_balances (segment, balance_date, balance_millions, currency) VALUES (?, ?, ?, ?);",
        core_rows + noise_rows,
    )
    con.commit()


def build_database(db_path: str):
    con = sqlite3.connect(db_path)
    try:
        create_schema(con)
        seed_data(con)
    finally:
        con.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB with goodwill balances.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
