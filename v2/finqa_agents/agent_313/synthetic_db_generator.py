import argparse
import sqlite3

"""
This script generates a very small SQLite database that contains exactly the
pieces of information required to answer the question:

    "What are the minimum lease payments in 2022 as a percentage of the present
    value of net minimum lease payments?"

We intentionally split the relevant information across *two* tables so that an
agent will be forced to make at least two hops (one table → another table) to
collect all numbers that are necessary for the final computation.

Schema
------
1. lease_payments
   • year_label TEXT PRIMARY KEY   -- e.g. "2018", "2022", "years thereafter"
   • amount_thousands INTEGER      -- stored in thousands of dollars

2. net_minimum_lease
   • id INTEGER PRIMARY KEY
   • description TEXT              -- description of the stored value
   • present_value_thousands INTEGER
"""

LEASE_PAYMENT_ROWS = [
    ("2018", 17188),
    ("2019", 17188),
    ("2020", 17188),
    ("2021", 17188),
    ("2022", 17188),
    ("years thereafter", 240625),
    ("total", 326565),
]

NET_MINIMUM_LEASE_ROW = (
    1,
    "present value of net minimum lease payments",
    34356,
)


def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Create tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payments (
            year_label TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_minimum_lease (
            id INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            present_value_thousands INTEGER NOT NULL
        );
        """
    )

    # 2. Insert data
    cur.executemany(
        "INSERT OR REPLACE INTO lease_payments (year_label, amount_thousands) VALUES (?, ?);",
        LEASE_PAYMENT_ROWS,
    )

    cur.execute(
        "INSERT OR REPLACE INTO net_minimum_lease (id, description, present_value_thousands) VALUES (?, ?, ?);",
        NET_MINIMUM_LEASE_ROW,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
