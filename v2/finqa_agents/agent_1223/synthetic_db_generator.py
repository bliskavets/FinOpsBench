import argparse
import sqlite3
import os

"""
Synthetic Database Generator for Liquidity Metrics
-------------------------------------------------
This script builds a minimal SQLite database that contains the data
necessary to answer the question:
    "What was the percentage increase of the HQLa in excess of net outflows 2016 to 2017?"

Schema
------
Table: liquidity_metrics
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    year            INTEGER  -- e.g., 2016, 2017
    metric_name     TEXT     -- e.g., "hqla_excess_net_outflows"
    value_billion   REAL     -- numeric value in billions of dollars

Only the rows strictly required to compute the answer are inserted.
Rows for other metrics or years will be added later in the augmented generator.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


def build_database(db_path: str):
    # Remove existing file for idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create table
    cursor.execute(
        """
        CREATE TABLE liquidity_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value_billion REAL NOT NULL
        );
        """
    )

    # Insert the exact numbers taken from the scenario table (in billions of dollars)
    data_rows = [
        (2016, "hqla_excess_net_outflows", 71.3),
        (2017, "hqla_excess_net_outflows", 82.1),
    ]
    cursor.executemany(
        "INSERT INTO liquidity_metrics (year, metric_name, value_billion) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for liquidity metrics.")
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be written. Defaults to synthetic_finance.db",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()