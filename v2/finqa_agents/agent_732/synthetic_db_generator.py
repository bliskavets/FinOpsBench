import argparse
import os
import sqlite3

"""
This script generates a very small SQLite database that contains only the
information necessary to answer the question:
"What is the net change in the balance of total liabilities for litigation
settlements during 2007?"

Schema (v1 – *non-augmented* environment):
------------------------------------------------
Table: litigation_liability_balances
    year INTEGER PRIMARY KEY
    balance_millions INTEGER  -- balance at year-end, in millions of USD

For the purposes of the problem we only need the 2006 and 2007 balances that
appear in the table embedded in the scenario description.
"""

def generate_db(db_path: str) -> None:
    # Wipe any existing DB file.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the minimal schema.
    cur.execute(
        """
        CREATE TABLE litigation_liability_balances (
            year INTEGER PRIMARY KEY,
            balance_millions INTEGER
        );
        """
    )

    # Insert the only two rows we truly need.
    rows = [
        (2006, 477),  # balance as of 31-Dec-2006
        (2007, 404),  # balance as of 31-Dec-2007
    ]
    cur.executemany(
        "INSERT INTO litigation_liability_balances (year, balance_millions) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()