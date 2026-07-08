import argparse
import sqlite3
import os

"""
This script constructs a *minimal* SQLite database that is sufficient to answer the
current task:  "What was the rate of the income tax benefit based on the stock
compensation (for 2015)?"  

The rate can be derived from two numeric inputs for the year 2015:
1. Total stock-based compensation expense (before tax)
2. Income-tax benefit related to that compensation (usually negative in the
   disclosure but we keep the signed value so that the downstream logic can take
   its absolute value when computing a positive rate).

Only a single table is therefore required at this stage.  Future steps will
augment this database with more tables and distracting records, but for now we
keep the structure lean and focused on correctness.
"""

def build_database(db_path: str):
    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: stock_compensation_summary
    #   year                 INTEGER PRIMARY KEY
    #   gross_compensation   REAL      -- before tax (USD millions)
    #   income_tax_benefit   REAL      -- usually negative (USD millions)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_compensation_summary (
            year INTEGER PRIMARY KEY,
            gross_compensation REAL NOT NULL,
            income_tax_benefit REAL NOT NULL
        );
        """
    )

    # Insert the three years of data supplied in the scenario
    rows = [
        (2013, 13.0, -5.0),
        (2014, 13.0, -5.0),
        (2015, 11.0, -4.0),
    ]
    cur.executemany(
        """INSERT OR REPLACE INTO stock_compensation_summary
            (year, gross_compensation, income_tax_benefit)
            VALUES (?, ?, ?);""",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()