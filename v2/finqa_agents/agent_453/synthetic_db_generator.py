import argparse
import sqlite3
import os

"""
Synthetic database generator for the initial (simple) version of the environment.
It creates the minimal schema required to compute the percentage growth in cash
dividends between 2010 and 2011 for the Chinese acetate ventures described in
the scenario.

Schema:
    dividends
        year INTEGER PRIMARY KEY
        amount_million REAL   -- cash dividend received (in million USD)

Rows inserted (based on the scenario text):
    2009 -> 56
    2010 -> 71
    2011 -> 78

Only the 2010 and 2011 rows are strictly required to answer the target
question, but we also record 2009 to make the table look more realistic.
"""

def build_database(db_path: str):
    # Remove existing database to ensure idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the "dividends" table
    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            amount_million REAL
        );
        """
    )

    # Insert synthetic rows derived from the scenario
    data = [
        (2009, 56.0),
        (2010, 71.0),
        (2011, 78.0),
    ]
    cur.executemany("INSERT INTO dividends (year, amount_million) VALUES (?, ?);", data)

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
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
