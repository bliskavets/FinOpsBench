import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains the numbers
necessary to compute the requested ratio:
    2016 value = 205.2 (millions)
    2015 value = 316.7 (millions)
The metric is stored in a dedicated table so that tool-builders can
retrieve it by metric name and year.
"""

def build_db(path: str):
    # Remove the file if it already exists to ensure idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Simple schema – one table is enough at this stage.
    cur.execute(
        """
        CREATE TABLE cash_flow_changes (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    metric_name = "changes_in_assets_liabilities_net"
    rows = [
        (2016, metric_name, 205.2),
        (2015, metric_name, 316.7),
        # Extra row for 2014 (not used, but makes the DB look realistic)
        (2014, metric_name, 295.6),
    ]

    cur.executemany(
        "INSERT INTO cash_flow_changes (year, metric, amount_million) VALUES (?,?,?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()