import argparse
import sqlite3
from pathlib import Path

"""
This script builds a **minimal** synthetic SQLite database that contains the data
necessary to answer the question:
    "what was the ratio of the reinsurance receivables and premium receivables
     from 2014 to 2013?"

The schema is purposely very small at this stage (will be augmented later):
    Table: receivable_metrics
        - year INTEGER PRIMARY KEY
        - reinsurance_premium_receivables INTEGER  -- stored in thousands of USD

The table is pre-populated with the two rows needed for the computation.
"""

def build_db(db_path: Path):
    # Create connection (will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to guarantee idempotency
    cur.execute("DROP TABLE IF EXISTS receivable_metrics;")

    # Create table
    cur.execute(
        """
        CREATE TABLE receivable_metrics (
            year INTEGER PRIMARY KEY,
            reinsurance_premium_receivables INTEGER
        );
        """
    )

    # Insert the two required rows (amounts in thousands of USD)
    rows = [
        (2013, 29905),
        (2014, 29497),
    ]
    cur.executemany(
        "INSERT INTO receivable_metrics (year, reinsurance_premium_receivables) VALUES (?, ?);",
        rows,
    )

    # Commit & close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for receivable ratios example.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
