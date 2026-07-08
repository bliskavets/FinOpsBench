import argparse
import sqlite3
import os

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script builds a minimal SQLite database that contains just enough
information to solve the task:
    "What percentage were North American consumer packaging net sales of
     total consumer packaging sales in 2014?"

Two tables are created:
1. consumer_packaging_sales
   Columns:
       year              INTEGER  PRIMARY KEY
       sales_million     REAL     -- total consumer packaging sales in millions

2. regional_packaging_sales
   Columns:
       region            TEXT
       year              INTEGER
       net_sales_million REAL     -- regional net sales in millions
   PRIMARY KEY (region, year)

For the basic environment we only load the rows that are strictly
necessary to answer the question, plus a couple of extra historical rows
for slight realism.
"""

def build_db(db_path: str):
    # Remove existing DB if present to start clean
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """CREATE TABLE consumer_packaging_sales (
                year            INTEGER PRIMARY KEY,
                sales_million   REAL NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE regional_packaging_sales (
                region              TEXT NOT NULL,
                year                INTEGER NOT NULL,
                net_sales_million   REAL NOT NULL,
                PRIMARY KEY (region, year)
            );"""
    )

    # Insert total consumer packaging sales (in millions)
    total_sales_rows = [
        (2012, 3170.0),
        (2013, 3435.0),
        (2014, 3403.0),  # the year we care about
    ]
    cur.executemany(
        "INSERT INTO consumer_packaging_sales (year, sales_million) VALUES (?, ?);",
        total_sales_rows,
    )

    # Insert regional net sales (in millions). Only North America is needed now.
    regional_sales_rows = [
        ("North America", 2012, 2000.0),  # 2.0 billion -> 2000 million
        ("North America", 2013, 2000.0),
        ("North America", 2014, 2000.0),
    ]
    cur.executemany(
        "INSERT INTO regional_packaging_sales (region, year, net_sales_million) VALUES (?, ?, ?);",
        regional_sales_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for packaging sales scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
