#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a lightweight SQLite database that contains only the information
required to compute the answer to the question:
"What was the net notional amounts of purchases and sales under SFAS 140 in
2003 (US$ billions)?"

Schema
------
Table: sfas140_transactions
    year                INTEGER  -- calendar year of reference (e.g., 2003)
    transaction_type    TEXT     -- either "purchase" or "sale"
    notional_billion    REAL     -- notional amount in US$ billions

The script is intentionally simple and inserts the minimal set of rows needed
for the task (plus one extra year to avoid hard-coding):
    (2003, purchase, 15)
    (2003, sale,     8)
    (2002, purchase,  8)
    (2002, sale,     13)

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""

import argparse
import sqlite3
from pathlib import Path


def build_database(path: Path) -> None:
    """Create SQLite DB at *path* and populate it with synthetic data."""
    # Remove pre-existing file (if any) to guarantee idempotency.
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table.
    cur.execute(
        """
        CREATE TABLE sfas140_transactions (
            year INTEGER NOT NULL,
            transaction_type TEXT NOT NULL CHECK(transaction_type IN ('purchase', 'sale')),
            notional_billion REAL NOT NULL,
            PRIMARY KEY (year, transaction_type)
        );
        """
    )

    # Insert the minimal rows + one distractor year (2002).
    rows = [
        (2003, "purchase", 15.0),
        (2003, "sale", 8.0),
        (2002, "purchase", 8.0),
        (2002, "sale", 13.0),
    ]
    cur.executemany(
        "INSERT INTO sfas140_transactions (year, transaction_type, notional_billion) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Output .db path")
    args = parser.parse_args()

    output_path = Path(args.output)
    build_database(output_path)


if __name__ == "__main__":
    main()
