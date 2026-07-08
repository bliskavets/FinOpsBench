import argparse
import sqlite3
from pathlib import Path

"""
This script creates a small SQLite database that contains exactly the information
required to compute the percentage change in Devon's level-3 plan assets from
2009 to 2010.

Schema
======
level3_plan_assets
------------------
year                INTEGER  Primary key – calendar year end (e.g. 2009)
balance_millions    REAL     Closing balance of level-3 plan assets (in USD millions)

The data are derived from the scenario:
 Year 2009 closing balance  = 51
 Year 2010 closing balance  = 58

Only those two years are inserted because they are sufficient for the requested
calculation.  Additional synthetic rows will be added later in the augmented
version of the database.
"""

def build_database(path: Path):
    # Ensure the parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)create the database file from scratch
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the lone table we currently need
    cur.execute(
        """
        CREATE TABLE level3_plan_assets (
            year INTEGER PRIMARY KEY,
            balance_millions REAL NOT NULL
        );
        """
    )

    # Insert the relevant records
    data = [
        (2009, 51.0),
        (2010, 58.0),
    ]
    cur.executemany("INSERT INTO level3_plan_assets (year, balance_millions) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for Devon level-3 plan assets question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()