import argparse
import sqlite3
import os
from datetime import date

def create_db(db_path: str):
    # Remove existing db if present for idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A single table that captures the granular commitment figures we need.
    cur.execute(
        """
        CREATE TABLE credit_commitments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL,
            as_of_date      TEXT NOT NULL,          -- ISO date (yyyy-mm-dd)
            region          TEXT NOT NULL,          -- 'US' | 'OutsideUS'
            amount_millions INTEGER NOT NULL        -- stored as integer number of USD millions
        )
        """
    )

    # Helper for bulk inserts
    def insert(as_of_date: str, category: str, region: str, amount: int):
        cur.execute(
            "INSERT INTO credit_commitments (category, as_of_date, region, amount_millions) VALUES (?,?,?,?)",
            (category, as_of_date, region, amount),
        )

    # Data for 31-Dec-2010 (values taken from the scenario table, in millions of USD)
    as_of_2010 = "2010-12-31"
    data_2010 = [
        ("commercial and similar letters of credit", 1544, 7430),
        ("one- to four-family residential mortgages", 2582, 398),
        ("revolving open-end loans secured by one- to four-family residential properties", 17986, 2948),
        ("commercial real estate construction and land development", 1813, 594),
        ("credit card lines", 573945, 124728),
        ("commercial and other consumer loan commitments", 124142, 86262),
    ]

    for category, us_val, outside_val in data_2010:
        insert(as_of_2010, category, "US", us_val)
        insert(as_of_2010, category, "OutsideUS", outside_val)

    # OPTIONAL: add some 2009 data (not required to answer the target question, but makes DB look more realistic)
    as_of_2009 = "2009-12-31"
    data_2009 = [
        ("commercial and similar letters of credit", 1210, 6001),
        ("one- to four-family residential mortgages", 900, 170),
        ("revolving open-end loans secured by one- to four-family residential properties", 21000, 2900),
        ("commercial real estate construction and land development", 1500, 204),
        ("credit card lines", 640000, 145495),
        ("commercial and other consumer loan commitments", 150000, 107342),
    ]
    for category, us_val, outside_val in data_2009:
        insert(as_of_2009, category, "US", us_val)
        insert(as_of_2009, category, "OutsideUS", outside_val)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Citigroup credit commitments scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)

if __name__ == "__main__":
    main()
