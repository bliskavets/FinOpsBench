import argparse
import sqlite3
import os

"""
Synthetic database generator for the pension-related metrics extracted from the scenario.
Only the information required to answer the question
"unrecognized prior service cost is what percent of prepaid pension cost as of December 31 1998?" 
is persisted.
The database contains a single table `pension_metrics` with the following schema:
    metric_name  TEXT PRIMARY KEY  -- descriptive name of the metric
    value        REAL             -- numeric amount associated with the metric
    as_of_date   TEXT             -- ISO date string (YYYY-MM-DD)

Two rows are inserted (amounts expressed in thousands, matching the source disclosure):
    1. "unrecognized prior service cost"   | 13455  | 1998-12-31
    2. "prepaid pension cost"              | 35603  | 1998-12-31
"""

def create_db(db_path: str):
    # Remove existing db if present to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE pension_metrics (
            metric_name TEXT PRIMARY KEY,
            value       REAL NOT NULL,
            as_of_date  TEXT NOT NULL
        );
        """
    )

    # Insert the two required rows
    data = [
        ("unrecognized prior service cost", 13455.0, "1998-12-31"),
        ("prepaid pension cost",            35603.0, "1998-12-31"),
    ]
    cur.executemany(
        "INSERT INTO pension_metrics (metric_name, value, as_of_date) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated sqlite database",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
