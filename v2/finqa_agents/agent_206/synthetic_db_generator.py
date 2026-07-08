import argparse
import sqlite3
import os

"""
Synthetic Database Generator for Financial Intangibles Example
-------------------------------------------------------------
This script builds a minimal SQLite database that contains exactly the
information required to compute the yearly amortization expense for the
"acquired technology" intangible asset described in the scenario.

Schema (very small on purpose):
1. intangible_assets
   - asset_name TEXT PRIMARY KEY
   - fair_value_thousands REAL   -- carrying value in thousands of USD

2. amortization_periods
   - asset_name TEXT PRIMARY KEY
   - useful_life_years REAL      -- estimated useful life in years

Only one logical asset ("acquired technology") is inserted but the
generator is written so that adding more rows later is trivial.
"""

def build_db(db_path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove existing db so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """CREATE TABLE intangible_assets (
                asset_name TEXT PRIMARY KEY,
                fair_value_thousands REAL
            );"""
    )

    cur.execute(
        """CREATE TABLE amortization_periods (
                asset_name TEXT PRIMARY KEY,
                useful_life_years REAL
            );"""
    )

    # Insert required rows (values taken from scenario)
    cur.execute(
        "INSERT INTO intangible_assets (asset_name, fair_value_thousands) VALUES (?, ?);",
        ("acquired technology", 457000.0),  # amount already expressed in thousands
    )

    cur.execute(
        "INSERT INTO amortization_periods (asset_name, useful_life_years) VALUES (?, ?);",
        ("acquired technology", 5.0),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
