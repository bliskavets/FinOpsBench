import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script creates a minimal SQLite database that contains exactly the
information required to solve the question:

    "In 2014 what was the ratio of the decrease in tax positions compared to
    the end balance?"

Schema
======
Table: valuation_allowance_changes
----------------------------------
    year INTEGER PRIMARY KEY
    decrease INTEGER      -- signed integer, negative for decreases
    end_balance INTEGER   -- year-end balance (positive integer)

For the sake of minimal reproducibility (and to make the environment *slightly*
non-trivial) we populate the table with three consecutive years here: 2012,
2013 and 2014.  Only the 2014 row is strictly needed for the answer, but the
extra rows will be useful for sanity-checking and make the dataset look more
realistic.

Values are taken directly from the markdown table in the prompt:
    Year  Decrease  Balance
    2012  -2059     19520
    2013  -5965     13555
    2014  -3176     10379
"""

def create_database(db_path: str):
    # Ensure the containing directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (idempotency) then create
    cur.execute("DROP TABLE IF EXISTS valuation_allowance_changes;")
    cur.execute(
        """
        CREATE TABLE valuation_allowance_changes (
            year INTEGER PRIMARY KEY,
            decrease INTEGER NOT NULL,
            end_balance INTEGER NOT NULL
        );
        """
    )

    # Insert data rows
    rows = [
        (2012, -2059, 19520),
        (2013, -5965, 13555),
        (2014, -3176, 10379),
    ]
    cur.executemany(
        "INSERT INTO valuation_allowance_changes (year, decrease, end_balance) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic finance DB successfully created at: {args.output}")


if __name__ == "__main__":
    main()