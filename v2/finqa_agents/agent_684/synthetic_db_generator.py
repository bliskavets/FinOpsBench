import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator for the financial scenario.
This script builds a small sqlite database that contains the
minimal set of relations required to answer the question:
    "What percentage of industrial packaging sales were represented by
     North-American industrial packaging net sales in 2013?"

Schema
------
1. industrial_packaging_sales
   • year  INTEGER  PRIMARY KEY
   • total_sales_billion  REAL

2. industrial_packaging_sales_by_region
   • year   INTEGER
   • region TEXT
   • sales_billion REAL
   • PRIMARY KEY (year, region)

Only the data needed to compute the 2013 percentage is strictly required,
but we also add 2011-2012 rows plus a few extra regions to make the
database look more realistic while still keeping the correct numbers for
2013.
"""

# ---------------------------------------------------------------------------
# Helper routines
# ---------------------------------------------------------------------------

def initialise_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop tables if they already exist (makes the script idempotent)
    cur.executescript(
        """
        DROP TABLE IF EXISTS industrial_packaging_sales;
        DROP TABLE IF EXISTS industrial_packaging_sales_by_region;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE industrial_packaging_sales (
            year INTEGER PRIMARY KEY,
            total_sales_billion REAL NOT NULL
        );

        CREATE TABLE industrial_packaging_sales_by_region (
            year INTEGER NOT NULL,
            region TEXT NOT NULL,
            sales_billion REAL NOT NULL,
            PRIMARY KEY (year, region),
            FOREIGN KEY (year) REFERENCES industrial_packaging_sales(year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert total sales
    totals = [
        (2011, 10.4),
        (2012, 13.3),
        (2013, 14.8),
    ]
    cur.executemany(
        "INSERT INTO industrial_packaging_sales (year, total_sales_billion) VALUES (?, ?);",
        totals,
    )

    # Insert regional breakdowns – numbers are only strictly correct for 2013.
    regional_rows = [
        # 2011
        (2011, "North America", 8.6),
        (2011, "EMEA", 1.1),
        (2011, "Latin America", 0.7),
        # 2012
        (2012, "North America", 11.6),
        (2012, "EMEA", 1.0),
        (2012, "Latin America", 0.7),
        # 2013 – critical for the answer
        (2013, "North America", 12.5),
        (2013, "EMEA", 1.3),
        (2013, "Latin America", 1.0),
    ]
    cur.executemany(
        "INSERT INTO industrial_packaging_sales_by_region (year, region, sales_billion) VALUES (?, ?, ?);",
        regional_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        initialise_db(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(Path(args.output))