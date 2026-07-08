import argparse
import os
import sqlite3

"""
This script generates a very small SQLite database that contains just enough
information to answer the question:
    "By how much did the effective income tax rate for continuing operations
     increase from 2005 to 2006?"

Schema (v1 – non-augmented):
-------------------------------------------------
Table: tax_rates
    year        INTEGER     -- calendar year
    rate_type   TEXT        -- e.g. "effective_income_tax_cont_ops"
    rate        REAL        -- percentage value (e.g. 44.8 for 44.8%)

Primary-key is the combination (year, rate_type).
Only one rate_type is stored because that is all we need for the minimal
(non-augmented) environment.
"""

def generate_db(db_path: str):
    # Remove existing file so that re-running the generator starts fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the schema
    cur.execute(
        """
        CREATE TABLE tax_rates (
            year INTEGER NOT NULL,
            rate_type TEXT NOT NULL,
            rate REAL NOT NULL,
            PRIMARY KEY (year, rate_type)
        );
        """
    )

    # Insert the three years we have data for
    rows = [
        (2004, "effective_income_tax_cont_ops", 36.2),
        (2005, "effective_income_tax_cont_ops", 36.3),
        (2006, "effective_income_tax_cont_ops", 44.8),
    ]
    cur.executemany(
        "INSERT INTO tax_rates (year, rate_type, rate) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate the synthetic finance SQLite database needed for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to write the SQLite database to (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
