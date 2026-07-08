import argparse
import sqlite3

"""
synthetic_db_generator.py

This script builds a tiny SQLite database that contains only the data needed to
answer the target question:
    "By how much does the total joint-venture debt from 2012-2016 exceed the
     joint-venture debt after 2016?"

Schema
------
joint_venture_debt
    year_label   TEXT    -- "2012", "2013", …, "2016", or "thereafter"
    amount       INTEGER -- debt amount in dollars (no thousands separator)

Only the seven rows that are required are inserted.
"""

def build_database(db_path: str) -> None:
    # Debt figures taken from the scenario’s markdown table
    debt_rows = [
        ("2012", 176_457),
        ("2013", 93_683),
        ("2014", 123_983),
        ("2015", 102_476),
        ("2016", 527_814),
        ("thereafter", 800_102),
        ("total", 1_824_515)  # included for completeness; not used in the answer
    ]

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS joint_venture_debt (
            year_label TEXT PRIMARY KEY,
            amount     INTEGER NOT NULL
        );
        """
    )

    # Insert data (idempotently replace on conflict)
    cur.executemany(
        """
        INSERT OR REPLACE INTO joint_venture_debt (year_label, amount)
        VALUES (?, ?);
        """,
        debt_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
