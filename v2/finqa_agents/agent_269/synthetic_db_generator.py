import argparse
import sqlite3
import os

"""
Synthetic Database Generator (Initial Version)
---------------------------------------------
This script builds a minimal SQLite database that is sufficient to answer the
question:  "What is the variation of the adjusted effective tax rate
considering the years 2018-2019?"

Schema (initial):
  adjusted_effective_tax_rate
    - year  INTEGER PRIMARY KEY
    - rate  REAL   -- percentage value, e.g. 19.4 for 19.4%

Only the rows relevant to the question are inserted, but the design allows for
more years to be added easily in future (e.g., during the augmented step).
"""

def build_db(db_path: str):
    # Remove existing DB so the script is idempotent in local runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE adjusted_effective_tax_rate (
            year INTEGER PRIMARY KEY,
            rate REAL
        );
        """
    )

    # Insert minimal ground-truth data
    tax_rates = [
        (2018, 18.6),  # 18.6%
        (2019, 19.4),  # 19.4%
    ]
    cur.executemany(
        "INSERT INTO adjusted_effective_tax_rate(year, rate) VALUES (?, ?);",
        tax_rates,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()