import argparse
import os
import sqlite3

"""
synthetic_db_generator.py
-------------------------
Creates a small SQLite database that contains just enough information
for computing the percentage of 2015 interest income relative to the
company’s cash, cash-equivalents & marketable securities balance at the
end of 2016.

Database file (default: synthetic_finance.db) schema:

1. cash_liquidity
   - year                INTEGER  (e.g., 2016)
   - cash_equivalents_mn REAL     (amount in millions)
   - PRIMARY KEY(year)

2. interest_income
   - year                INTEGER  (e.g., 2015)
   - interest_income_mn  REAL     (amount in millions)
   - PRIMARY KEY(year)

The concrete numbers are taken from the narrative in the scenario:
   cash_equivalents 2016 : 1,100.6  (millions)
   interest income  2016 :   20.1  (millions)  – inserted for realism only
   interest income  2015 :   22.8  (millions)  – this value is required

Only those rows are inserted that are necessary (plus a tiny bit of
irrelevant data for realism). You are welcome to extend the database in
later augmented steps.
"""

def create_database(db_path: str):
    # Remove existing file so the script can be re-run idempotently.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create the tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE cash_liquidity (
            year                INTEGER PRIMARY KEY,
            cash_equivalents_mn REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_income (
            year               INTEGER PRIMARY KEY,
            interest_income_mn REAL NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert the synthetic rows
    # ------------------------------------------------------------------
    cash_rows = [
        (2016, 1100.6),  # real figure needed for the answer
    ]

    interest_rows = [
        (2016, 20.1),   # extra context (not strictly needed)
        (2015, 22.8),   # value required for the answer
    ]

    cur.executemany("INSERT INTO cash_liquidity VALUES (?, ?)", cash_rows)
    cur.executemany("INSERT INTO interest_income VALUES (?, ?)", interest_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
