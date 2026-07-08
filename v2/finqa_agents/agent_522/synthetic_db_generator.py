import argparse
import sqlite3

"""
Synthetic database generator for the finance scenario (basic version).
This generator only creates the minimal schema and rows that are required to
answer the following question:

    "What percentage were North American consumer packaging net sales of total
     consumer packaging sales in 2011?"

The database consists of two tables:

1. total_consumer_sales
   ---------------------------------------------
   | year INTEGER PRIMARY KEY | sales REAL |
   ---------------------------------------------
   The sales column stores total consumer packaging sales in *millions* of US
   dollars for the given year.

2. regional_consumer_sales
   ------------------------------------------------------------------------
   | year INTEGER | region TEXT | sales REAL | PRIMARY KEY(year, region) |
   ------------------------------------------------------------------------
   The sales column stores regional consumer-packaging net sales in *millions*
   of US dollars for the given year.

Only the rows needed for the computation are inserted, but the schema is
flexible enough to accommodate more data in future, especially for the
upcoming augmented version.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_consumer_sales (
            year INTEGER PRIMARY KEY,
            sales REAL -- in millions of USD
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regional_consumer_sales (
            year INTEGER,
            region TEXT,
            sales REAL, -- in millions of USD
            PRIMARY KEY (year, region)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal rows needed for 2010-2012."""
    cur = conn.cursor()

    # Data derived from the scenario / table
    # Total Consumer Packaging Sales (in millions)
    total_rows = [
        (2010, 3400.0),
        (2011, 3710.0),
        (2012, 3170.0),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO total_consumer_sales (year, sales) VALUES (?, ?);",
        total_rows,
    )

    # Regional (North American) Consumer Packaging Net Sales (in millions)
    regional_rows = [
        (2010, "North America", 2400.0),  # 2.4 billion
        (2011, "North America", 2500.0),  # 2.5 billion
        (2012, "North America", 2000.0),  # 2.0 billion
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO regional_consumer_sales (year, region, sales) VALUES (?, ?, ?);",
        regional_rows,
    )

    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
