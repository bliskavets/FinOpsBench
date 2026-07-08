import sqlite3, argparse, random, os, sys

"""
This script creates a **very small** synthetic SQLite database that is JUST sufficient to
answer the question:
    "What is the percentage change in client deposits from 2017 to 2018?"

Schema (minimal version)
------------------------
Table: deposit_balances
    year            INTEGER  -- calendar year of the balance
    deposit_type    TEXT     -- e.g., 'client deposits', 'wholesale cds', ...
    amount_million  INTEGER  -- balance in millions of dollars

Only the rows that are strictly required for solving the task are inserted here.  All
additional complexity will be added later in the augmented generator.
"""

def build_core_dataset(cur):
    """Insert the absolutely necessary rows for the task."""
    # Data taken from the scenario table (in millions)
    deposits = [
        (2017, "client deposits", 176_693),
        (2018, "client deposits", 180_149),
    ]

    cur.executemany(
        "INSERT INTO deposit_balances (year, deposit_type, amount_million) VALUES (?,?,?)",
        deposits,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to create")
    args = parser.parse_args()

    # Remove the file if it already exists so that reruns start fresh.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # --- schema definition
    cur.execute(
        """
        CREATE TABLE deposit_balances (
            year            INTEGER NOT NULL,
            deposit_type    TEXT    NOT NULL,
            amount_million  INTEGER NOT NULL,
            PRIMARY KEY (year, deposit_type)
        );
        """
    )

    # populate with the core dataset needed for the task
    build_core_dataset(cur)

    conn.commit()
    conn.close()

    # Print a short confirmation so that manual runs give some feedback.
    print(f"Synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()