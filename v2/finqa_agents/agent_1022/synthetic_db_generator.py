import argparse
import sqlite3
from datetime import date

"""
This script generates a **minimal** SQLite database containing just enough
information to answer the question:
    "with no additional approvals if the rate of issuance under the restricted
     stock plan for non-management directors continues how many years of stock
     to issue remain?"

Schema
------
1. director_restricted_stock_issuances
   • year INTEGER  – Fiscal year of the award
   • shares INTEGER – Number of restricted stock shares awarded
   • units  INTEGER – Number of restricted stock units awarded

2. director_restricted_stock_available
   • as_of DATE     – Statement date (ISO-8601)
   • shares_available INTEGER – Remaining shares that may be issued under the plan at that date

Only the data points required to compute the answer are inserted.
"""


def create_schema(cur):
    cur.execute(
        """
        CREATE TABLE director_restricted_stock_issuances (
            year INTEGER PRIMARY KEY,
            shares INTEGER NOT NULL,
            units  INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE director_restricted_stock_available (
            as_of TEXT PRIMARY KEY,              -- stored as ISO date string
            shares_available INTEGER NOT NULL
        );
        """
    )


def populate_data(cur):
    # Data extracted from the scenario description.
    # Fiscal 2018 awards to non-management directors.
    cur.execute(
        "INSERT INTO director_restricted_stock_issuances (year, shares, units) VALUES (?,?,?);",
        (2018, 12228, 2038),
    )

    # Shares still available for issuance as of 2018-09-30.
    cur.execute(
        "INSERT INTO director_restricted_stock_available (as_of, shares_available) VALUES (?,?);",
        (date(2018, 9, 30).isoformat(), 159965),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()