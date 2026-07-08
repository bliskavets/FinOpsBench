import argparse
import sqlite3
import os

"""
This script generates a very small SQLite database that contains only the
information required to calculate the growth rate in operating profit for the
aeronautics segment between 2010 and 2011.

Table structure
---------------
AeronauticsOperatingProfit
    year INTEGER PRIMARY KEY
    operating_profit REAL  -- values expressed in millions

Rows inserted
-------------
    2010 | 1498
    2011 | 1630
    2012 | 1699  -- included for completeness

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""

def create_db(path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove existing file to start fresh
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS AeronauticsOperatingProfit (
            year INTEGER PRIMARY KEY,
            operating_profit REAL NOT NULL
        );
        """
    )

    # Insert the required rows
    data = [
        (2010, 1498.0),
        (2011, 1630.0),
        (2012, 1699.0),
    ]
    cur.executemany(
        "INSERT INTO AeronauticsOperatingProfit (year, operating_profit) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
