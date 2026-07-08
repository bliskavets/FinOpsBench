import argparse
import os
import sqlite3

"""
This script generates a minimal synthetic SQLite database that contains the data
required to answer the question:
    "What is the growth rate in the balance of unrecognized tax benefits during 2011?"

The database has just one table – `unrecognized_tax_benefits` – holding the
relevant balances for each year and description.  Only the data needed for the
calculation is inserted, keeping the initial version of the environment as
simple as possible.  (Additional complexity will be introduced in the augmented
version.)

Schema:
    CREATE TABLE unrecognized_tax_benefits (
        year INTEGER NOT NULL,
        description TEXT NOT NULL,
        amount INTEGER NOT NULL,
        PRIMARY KEY (year, description)
    );

Rows inserted (all amounts are expressed in thousands):
    (2011, 'beginning balance', 156925)
    (2011, 'ending balance',    163607)
    (2010, 'beginning balance', 218040)      -- extra row (not strictly needed)
    (2010, 'ending balance',    156925)      -- extra row (decoy)
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

def generate_database(db_path: str = DEFAULT_DB_PATH):
    # Remove existing DB if present to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            year        INTEGER NOT NULL,
            description TEXT    NOT NULL,
            amount      INTEGER NOT NULL,
            PRIMARY KEY (year, description)
        );
        """
    )

    # Insert synthetic data (amounts are in thousands of dollars)
    rows = [
        (2011, "beginning balance", 156925),
        (2011, "ending balance",    163607),
        # Additional year (decoy / context)
        (2010, "beginning balance", 218040),
        (2010, "ending balance",    156925),
    ]
    cur.executemany(
        "INSERT INTO unrecognized_tax_benefits (year, description, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the synthetic SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
