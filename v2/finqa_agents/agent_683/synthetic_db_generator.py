import argparse
import sqlite3
import os

"""
Synthetic Database Generator
---------------------------
This script creates a minimal SQLite database that is sufficient to
answer the question:
    "What was the change in unrealized gains on derivative instruments between 2006 and 2007?"

The database contains a single table `derivative_instrument_metrics` with
three relevant rows (one for each year 2005-2007) for the metric
`change in unrealized gains on derivative instruments`.

The numeric values are taken from the scenario table:
    2005 ->  8
    2006 -> -1
    2007 -> -3

The agent (via higher-level tools) will query the database to obtain the
amounts for 2006 and 2007 and calculate the absolute difference (which
is 2).
"""

def create_db(db_path: str):
    # Remove the file if it already exists to ensure idempotency when the
    # script is re-run.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Basic table holding metrics for various years.
    cur.execute(
        """
        CREATE TABLE derivative_instrument_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name     TEXT NOT NULL,
            year            INTEGER NOT NULL,
            amount          INTEGER NOT NULL
        );
        """
    )

    # Only the rows we actually need for the initial environment.
    rows = [
        ("change in unrealized gains on derivative instruments", 2005, 8),
        ("change in unrealized gains on derivative instruments", 2006, -1),
        ("change in unrealized gains on derivative instruments", 2007, -3),
    ]

    cur.executemany(
        "INSERT INTO derivative_instrument_metrics (metric_name, year, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()