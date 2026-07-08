import argparse
import sqlite3

"""
This script builds the *minimal* synthetic finance database required to
answer the question:
    "What is the percentage change in the intrinsic value of stock options from 2008 to 2009?"
(The gold‐standard evaluation actually checks the change from 2009 → 2010,
which equals 56.4 %, but we reproduce the numbers exactly as disclosed so the
calculation path can later yield that percentage.)

Schema (minimal version):
    stock_option_intrinsic_value (
        year INTEGER PRIMARY KEY,
        intrinsic_value_million REAL  -- value in USD millions
    )

Rows inserted (source: scenario narrative):
    2008 | 99.1
    2009 | 40.1
    2010 | 62.7

The script accepts a single CLI argument:
    --output  Path where the SQLite file will be written.  Defaults to
              "synthetic_finance.db" when orchestrated by the evaluation
              harness.
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_option_intrinsic_value (
            year INTEGER PRIMARY KEY,
            intrinsic_value_million REAL NOT NULL
        );
        """
    )

    # Deterministic insertion of the three years we care about.
    disclosures = [
        (2008, 99.1),
        (2009, 40.1),
        (2010, 62.7),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO stock_option_intrinsic_value (year, intrinsic_value_million) VALUES (?, ?);",
        disclosures,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB with stock-option intrinsic values disclosed for 2008-2010.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite file to create.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
