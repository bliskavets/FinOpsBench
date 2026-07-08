import argparse
import sqlite3
import os

"""
This script creates a synthetic finance-themed SQLite database that contains just
enough information to compute the requested percentage.

Schema
------
contingent_acquisition_payments
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    year        INTEGER                 -- calendar year (e.g. 2013)
    category    TEXT                    -- e.g. "deferred_acquisition_payments"
    amount      REAL                    -- amount in millions of USD

Only the figures present in the disclosure excerpt are inserted.  Including the
surplus years / categories (although not strictly required for the answer)
helps to make subsequent environments slightly less trivial while still keeping
the DB compact.
"""

DATA = {
    2013: {
        "deferred_acquisition_payments": 26.0,
        "redeemable_noncontrolling_interests_and_call_options": 20.5,
        "total_contingent_acquisition_payments": 46.5,
        "cash_compensation_expense": -0.7,
        "total": 45.8,
    },
    2014: {
        "deferred_acquisition_payments": 12.4,
        "redeemable_noncontrolling_interests_and_call_options": 43.8,
        "total_contingent_acquisition_payments": 56.2,
        "cash_compensation_expense": -0.6,
        "total": 55.6,
    },
    2015: {
        "deferred_acquisition_payments": 9.7,
        "redeemable_noncontrolling_interests_and_call_options": 32.9,
        "total_contingent_acquisition_payments": 42.6,
        "cash_compensation_expense": -0.8,
        "total": 41.8,
    },
    2016: {
        "deferred_acquisition_payments": 46.4,
        "redeemable_noncontrolling_interests_and_call_options": 5.7,
        "total_contingent_acquisition_payments": 52.1,
        "cash_compensation_expense": -0.2,
        "total": 51.9,
    },
    2017: {
        "deferred_acquisition_payments": 18.9,
        "redeemable_noncontrolling_interests_and_call_options": 2.2,
        "total_contingent_acquisition_payments": 21.1,
        "cash_compensation_expense": 0.0,
        "total": 21.1,
    },
    9999: {  # using 9999 to represent "thereafter"
        "deferred_acquisition_payments": 2.0,
        "redeemable_noncontrolling_interests_and_call_options": 10.6,
        "total_contingent_acquisition_payments": 12.6,
        "cash_compensation_expense": 0.0,
        "total": 12.6,
    },
}


def create_db(path: str):
    # remove if exists for idempotency in local testing
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE contingent_acquisition_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # Insert data
    for year, categories in DATA.items():
        for category, amount in categories.items():
            cur.execute(
                "INSERT INTO contingent_acquisition_payments (year, category, amount) VALUES (?,?,?)",
                (year, category, amount),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()