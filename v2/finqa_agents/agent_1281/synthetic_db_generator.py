#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that holds synthetic data required to answer the
question: "what was the change in millions of total trade receivables net from
2015 to 2016?"  The database intentionally mimics a tiny fragment of a real
financial reporting system.

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db

The script will create (or overwrite) the specified SQLite file and populate it
with one table:

1. trade_receivables
   ---------------------------------------------------------------------------
   | id | year | category                   | amount_millions |
   ---------------------------------------------------------------------------
   The table stores different receivable metrics broken down by year.

Only the rows needed to compute the requested change are included at this stage
(i.e., the `total trade receivables net` category for the years 2015 and 2016).
Future, augmented versions of the generator may expand both schema and data for
increased complexity.
"""

import argparse
import os
import sqlite3
from typing import List, Tuple

DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS trade_receivables (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    year              INTEGER NOT NULL,
    category          TEXT    NOT NULL,
    amount_millions   REAL    NOT NULL
);
"""

# ---------------------------------------------------------------------------
# Synthetic rows required for the question.
# ---------------------------------------------------------------------------
TRADE_RECEIVABLE_ROWS: List[Tuple[int, str, float]] = [
    # year, category,                     amount in millions
    (2015, "total trade receivables net", 1731.0),
    (2016, "total trade receivables net", 1639.0),
]


def generate_database(db_path: str) -> None:
    """Create the SQLite database and insert synthetic data."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # (Re)create the database
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.executescript(DB_SCHEMA)

        # Clear any pre-existing data to make the script idempotent
        cursor.execute("DELETE FROM trade_receivables")

        cursor.executemany(
            "INSERT INTO trade_receivables (year, category, amount_millions) VALUES (?, ?, ?)",
            TRADE_RECEIVABLE_ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database generated at: {args.output}")


if __name__ == "__main__":
    main()
