import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script creates a minimal SQLite database that contains the historical
value of several market indices for each year from 2010-2015.  Only the data
necessary to answer the question *"what was the 5-year return of the S&P
Financial Index?"* are strictly required, but we also include data for the
other indices mentioned in the scenario so the environment looks realistic.

Schema
======
index_values
------------
index_name  TEXT        (e.g., "s&p financial index")
year        INTEGER     (calendar year, e.g., 2010)
value       REAL        (the cumulative return value shown in the table)
PRIMARY KEY (index_name, year)
"""

# Raw data extracted from the scenario table
RAW_TABLE = {
    "jpmorgan chase":      {2010: 100.00, 2011:  80.03, 2012: 108.98, 2013: 148.98, 2014: 163.71, 2015: 177.40},
    "kbw bank index":      {2010: 100.00, 2011:  76.82, 2012: 102.19, 2013: 140.77, 2014: 153.96, 2015: 154.71},
    "s&p financial index": {2010: 100.00, 2011:  82.94, 2012: 106.78, 2013: 144.79, 2014: 166.76, 2015: 164.15},
    "s&p 500 index":       {2010: 100.00, 2011: 102.11, 2012: 118.44, 2013: 156.78, 2014: 178.22, 2015: 180.67},
}

def build_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Drop the table if it already exists to ensure idempotency
    cur.execute("DROP TABLE IF EXISTS index_values")

    cur.execute(
        """
        CREATE TABLE index_values (
            index_name TEXT NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL NOT NULL,
            PRIMARY KEY (index_name, year)
        )
        """
    )

    # Insert rows
    rows = [
        (idx, yr, val)
        for idx, yearly in RAW_TABLE.items()
        for yr, val in yearly.items()
    ]
    cur.executemany("INSERT INTO index_values VALUES (?, ?, ?)", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()