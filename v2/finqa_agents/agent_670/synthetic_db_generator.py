import argparse
import sqlite3
import os

"""
Synthetic database generator (step 2).

This script builds a *minimal* SQLite database that contains just the data
required to work out the answer to the question:
    "In 2008, how much of the compensation will be used on stock purchases if
     the employees used 20 % of their compensation?"

Logic recap (from initial_solution):
1. Determine the 2008 compensation expense for restricted stock → 5.7 million.
2. Take 20 % of that amount → 1.14 million.

Therefore the DB needs the compensation-expense figure for 2008 (and we also
add the numbers for 2007 & 2006 plus a couple of decoy rows to make the table
look more realistic).

Schema
------
restricted_stock_compensation
    year            INTEGER  (primary key)
    amount_million  REAL     (total compensation expense for that year, in M$)
"""

def build_db(path: str) -> None:
    # Ensure parent dir exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()

        # Drop table if it exists (idempotent generation)
        cur.execute("DROP TABLE IF EXISTS restricted_stock_compensation;")

        # Create table
        cur.execute(
            """
            CREATE TABLE restricted_stock_compensation (
                year            INTEGER PRIMARY KEY,
                amount_million  REAL NOT NULL
            );
            """
        )

        # Insert the core data extracted from the scenario
        data = [
            (2008, 5.7),
            (2007, 2.7),
            (2006, 1.6),
            # a couple of unrelated / decoy years to make things less direct
            (2005, 1.2),
            (2004, 0.9),
        ]
        cur.executemany(
            "INSERT INTO restricted_stock_compensation(year, amount_million) VALUES (?, ?);",
            data,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
