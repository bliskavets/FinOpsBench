import argparse
import os
import sqlite3

"""
This script generates a very small SQLite database that contains only the
information required to answer the question:

"What was the percentage change in total operating expenses between 2016 and
2018?"

The database consists of a single table, `financial_metrics`, that stores a
metric name, the fiscal year and the numeric value for that year.  We only add
the rows that are strictly necessary (plus 2017 for completeness) so that the
answer can be computed by querying the database.
"""

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS financial_metrics")
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name  TEXT NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            value_musd   REAL NOT NULL -- value expressed in millions of USD
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = [
        ("total operating expenses", 2016, 5042.0),
        ("total operating expenses", 2017, 3814.0),
        ("total operating expenses", 2018, 2272.0),
    ]
    cur.executemany(
        "INSERT INTO financial_metrics (metric_name, fiscal_year, value_musd) VALUES (?,?,?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created.")
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # (Re)create database
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()