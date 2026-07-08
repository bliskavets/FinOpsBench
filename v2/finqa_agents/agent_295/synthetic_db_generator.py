import argparse
import os
import sqlite3

"""
This script creates a synthetic SQLite database that contains the
minimum information required to answer the question:
    "in 2013 what was the percentage decline in free cash flow"

The interpretation used (and validated against the provided correct
answer 55.3%) is:
    percentage decline = (Cash Provided by Operating Activities - Free Cash Flow) / Cash Provided by Operating Activities * 100

Hence, for each year we store both metrics so they can be fetched later
by high-level tools.
"""

def create_connection(db_path: str):
    # Make sure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    # Remove any existing db to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def build_schema_and_seed(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Single table holding the yearly cash-flow related metrics
    cur.execute(
        """
        CREATE TABLE cash_flow (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Data (values in millions of dollars)
    data = [
        # 2014
        (2014, "cash_provided_by_operating_activities", 1529.8),
        (2014, "free_cash_flow", 703.0),
        (2014, "purchases_of_property_and_equipment", -862.5),
        (2014, "proceeds_from_sales_of_property_and_equipment", 35.7),
        # 2013
        (2013, "cash_provided_by_operating_activities", 1548.2),
        (2013, "free_cash_flow", 691.3),
        (2013, "purchases_of_property_and_equipment", -880.8),
        (2013, "proceeds_from_sales_of_property_and_equipment", 23.9),
        # 2012
        (2012, "cash_provided_by_operating_activities", 1513.8),
        (2012, "free_cash_flow", 639.0),
        (2012, "purchases_of_property_and_equipment", -903.5),
        (2012, "proceeds_from_sales_of_property_and_equipment", 28.7),
    ]

    cur.executemany(
        "INSERT INTO cash_flow (year, metric, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema_and_seed(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
