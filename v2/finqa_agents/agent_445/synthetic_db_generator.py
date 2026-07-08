import argparse
import sqlite3
import os

"""
This script generates a minimal SQLite database that contains the
information necessary to answer the question:
"What was the average effective tax rates for 2010, 2009 and 2008?"

The database will have a single table called `tax_rates` with the
following schema:
    year INTEGER PRIMARY KEY
    effective_rate REAL   -- stored as the percentage number, e.g. 24 -> 24.0

Only the rows that are strictly required to derive the answer are
inserted. Later steps (augmented db) will extend this structure.
"""

def generate_db(path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cursor = conn.cursor()

    # Create table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_rates (
            year INTEGER PRIMARY KEY,
            effective_rate REAL
        );
        """
    )

    # Insert the required data
    data = [
        (2010, 24.0),
        (2009, 32.0),
        (2008, 32.0),
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO tax_rates (year, effective_rate) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()
    print(f"Synthetic database created at {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()