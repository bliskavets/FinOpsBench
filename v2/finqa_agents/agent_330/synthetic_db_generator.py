import argparse
import sqlite3

"""
This script generates a tiny synthetic SQLite database that holds just enough
information to answer the question:
    "By how much did the effective tax rate decrease from 2002 to 2003?"

Schema (very small – will be made richer in the augmented version):
-------------------------------------------------------------------
  tax_rates
    year                INTEGER PRIMARY KEY
    effective_tax_rate  REAL      -- stored as percentage number, e.g. 36.6

Only the rows needed for the computation are inserted (2001-2003).  This keeps
step-2 minimal while still forcing the future agent to query the DB to retrieve
both years and subtract them.
"""

def create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_rates (
            year INTEGER PRIMARY KEY,
            effective_tax_rate REAL
        );
        """
    )


def populate_data(cur: sqlite3.Cursor):
    # Effective tax rate values taken from the scenario table.
    data = [
        (2001, 37.1),
        (2002, 42.1),
        (2003, 36.6),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO tax_rates (year, effective_tax_rate) VALUES (?, ?);",
        data,
    )


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for tax-rate question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    main(args.output)
