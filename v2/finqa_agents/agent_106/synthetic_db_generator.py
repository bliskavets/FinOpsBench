"""Synthetic database generator for the Performance Coatings sales question.

Creates an SQLite database with the minimum schema required to derive the 2008
Performance Coatings sales excluding foreign-currency translation (FX) impact.

Schema
------
1. segments_sales
   - segment_name  TEXT
   - year          INTEGER
   - net_sales_mil REAL   (net sales expressed in millions of USD)
   PRIMARY KEY (segment_name, year)

2. segments_fx_impact
   - segment_name  TEXT
   - year          INTEGER  (the year whose *reported* sales include the FX
                              effect described)
   - fx_pct_of_prev_year REAL  (FX translation benefit expressed as a decimal
                                fraction of the *previous* year’s sales)
   PRIMARY KEY (segment_name, year)

Only the rows strictly necessary to compute the required answer are inserted.
"""

import argparse
import sqlite3
from pathlib import Path


def create_db(path: Path):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments_sales (
            segment_name TEXT,
            year INTEGER,
            net_sales_mil REAL,
            PRIMARY KEY (segment_name, year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments_fx_impact (
            segment_name TEXT,
            year INTEGER,
            fx_pct_of_prev_year REAL,
            PRIMARY KEY (segment_name, year)
        );
        """
    )

    # Insert minimal rows needed for the task
    sales_rows = [
        ("Performance Coatings", 2007, 3811),  # in millions
        ("Performance Coatings", 2008, 4716),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO segments_sales VALUES (?,?,?);",
        sales_rows,
    )

    fx_rows = [
        # FX benefit on 2008 reported sales relative to 2007 base was +2 %
        ("Performance Coatings", 2008, 0.02),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO segments_fx_impact VALUES (?,?,?);",
        fx_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    create_db(db_path)


if __name__ == "__main__":
    main()