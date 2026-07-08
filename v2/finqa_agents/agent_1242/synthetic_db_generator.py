import argparse
import sqlite3
import os

"""
Synthetic database generator for the Under Armour sponsorship-payment disclosure example.
The resulting SQLite file will contain only the information necessary to compute the
percentage of total future minimum sponsorship payments that is due in the next three
calendar years (2017-2019).

Schema:
1. future_sponsorship_payments
   Columns:
       year_bucket TEXT PRIMARY KEY  -- e.g. "2017", "2022 and thereafter"
       amount_thousands INTEGER      -- monetary amount in thousands of USD

2. disclosure_totals
   Columns:
       key TEXT PRIMARY KEY          -- descriptive key, here only one row: "total_future_minimum"
       amount_thousands INTEGER
"""

def build_database(db_path: str) -> None:
    # Remove existing DB to ensure idempotency when the script is re-run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE future_sponsorship_payments (
            year_bucket TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE disclosure_totals (
            key TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # Insert the year-bucketed minimum payment obligations (in thousands)
    data = [
        ("2017", 176_138),
        ("2018", 166_961),
        ("2019", 142_987),
        ("2020", 124_856),
        ("2021", 118_168),
        ("2022 and thereafter", 626_495),
    ]
    cur.executemany("INSERT INTO future_sponsorship_payments VALUES (?, ?)", data)

    # Insert the grand total stated in the disclosure
    cur.execute(
        "INSERT INTO disclosure_totals VALUES (?, ?)",
        ("total_future_minimum", 1_355_605),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()