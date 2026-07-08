import argparse
import os
import sqlite3

"""
synthetic_db_generator.py
-------------------------
Creates a minimal SQLite database containing the numbers needed to answer the
question:
    "The segment sales decrease in 2010 was what percent of the decrease in 2009?"

For the purposes of this benchmark, only the Metal Beverage Packaging – Europe
segment is inserted (years 2008-2010).

Schema
======
segment_financials
    id           INTEGER PRIMARY KEY
    segment      TEXT                     (e.g., "Metal Beverage Packaging, Europe")
    fiscal_year  INTEGER                  (e.g., 2008)
    net_sales    REAL                     (in millions USD)

The data come directly from the table embedded in the scenario description.
"""

def create_connection(db_path: str):
    """Create a SQLite connection (and file) at *db_path*."""
    # Remove existing DB to allow idempotent runs of the generator.
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE segment_financials (
            id INTEGER PRIMARY KEY,
            segment TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            net_sales REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    segment = "Metal Beverage Packaging, Europe"
    data = [
        # (segment, fiscal_year, net_sales in millions)
        (segment, 2008, 1868.7),
        (segment, 2009, 1739.5),
        (segment, 2010, 1697.6),
    ]

    cur.executemany(
        "INSERT INTO segment_financials (segment, fiscal_year, net_sales) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
