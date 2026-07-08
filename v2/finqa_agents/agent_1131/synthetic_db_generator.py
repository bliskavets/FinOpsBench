import argparse
import os
import sqlite3

"""
This script creates a minimal Sqlite database that contains just enough
information to answer the following question about the scenario:

    "What was the ratio of the company investment in FHLB stock of for 2013 to 2012?"

The only necessary data are the two yearly investment amounts (in millions of
U.S. dollars).  We model this with one simple table:

    fhlb_stock_investment(year INTEGER PRIMARY KEY, investment_million REAL)

Rows inserted (based on the scenario text):
    2012 -> 67.4
    2013 -> 61.4

The database file is written to the path supplied via the --output argument.
"""

def create_db(db_path: str):
    # Remove existing db if present (to allow re-generation without errors)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE fhlb_stock_investment (
            year INTEGER PRIMARY KEY,
            investment_million REAL NOT NULL
        );
        """
    )

    # Insert the two relevant rows
    investments = [
        (2012, 67.4),
        (2013, 61.4),
    ]
    cur.executemany(
        "INSERT INTO fhlb_stock_investment(year, investment_million) VALUES (?, ?);",
        investments,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite DB file")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
