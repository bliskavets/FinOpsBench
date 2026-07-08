import argparse
import sqlite3
import os

"""
This script builds a tiny SQLite database that contains just enough
information to compute the ratio requested in the question:
    "north american industrial packaging net sales where what percent of industrial packaging sales in 2011?"

The database is minimal at this stage – it will be expanded later in the
`synthetic_db_generator_augmented.py` file.  For now we only need:
  1. The overall Industrial Packaging sales in 2011 (global figure).
  2. The North-American Industrial Packaging sales in 2011 (regional figure).

Schema
------
Table: sales
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    segment         TEXT            -- e.g. "Industrial Packaging"
    region          TEXT            -- e.g. "North America" or "Global" (NULL accepted)
    year            INTEGER         -- fiscal year
    amount_billion  REAL            -- sales amount expressed in billions of USD

Only two records are inserted:
    (Industrial Packaging, Global,        2011, 10.43)
    (Industrial Packaging, North America, 2011,  8.6)
"""

def build_db(path: str):
    # Remove previous db if exists to start fresh
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            region TEXT,
            year INTEGER NOT NULL,
            amount_billion REAL NOT NULL
        );
        """
    )

    # Insert required rows
    rows = [
        ("Industrial Packaging", "Global",        2011, 10.43),
        ("Industrial Packaging", "North America", 2011,  8.6),
    ]

    cur.executemany("INSERT INTO sales (segment, region, year, amount_billion) VALUES (?, ?, ?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite database to create.")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
