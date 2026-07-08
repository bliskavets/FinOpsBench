import argparse
import sqlite3
import os

"""
This script generates a *minimal* SQLite database needed to compute the growth
rate in net revenue for Entergy Wholesale Commodities between 2012 and 2013.

The database is intentionally simple at this stage (step-2).  It contains a
single table `net_revenue` with the columns:
    - fiscal_year  INTEGER PRIMARY KEY
    - amount_million REAL  -- expressed in USD millions

Rows for 2012 and 2013 are inserted using the exact values found in the
scenario description.  Extra rows and additional tables will be introduced in
later (augmented) steps to increase the environment’s complexity.
"""

def create_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create table every time for idempotency
    cur.execute("DROP TABLE IF EXISTS net_revenue;")
    cur.execute(
        """
        CREATE TABLE net_revenue (
            fiscal_year INTEGER PRIMARY KEY,
            amount_million REAL
        );
        """
    )

    # Insert the two years that matter for this step
    data = [
        (2012, 1854.0),
        (2013, 1802.0),
    ]
    cur.executemany("INSERT INTO net_revenue VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to generate.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
