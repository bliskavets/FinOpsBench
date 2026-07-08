#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains exactly the information
required to answer the question:
    "for 2012 quarterly residential mortgage repurchase claims, what was the
     change in millions between originations from first and second quarter of
     2007?"

The database consists of a single table – `repurchase_claims` – that stores
unresolved repurchase-claim unpaid-principal balances (in millions of USD) by
vintage year and quarter-end date.

Only the two records that are needed for the 2007 vintage in 2012 (Q1 and Q2)
are inserted.

Schema
======
repurchase_claims
-----------------
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    vintage_year     INTEGER        -- the loan-origination vintage year
    quarter_end      TEXT           -- ISO date string of the quarter end
    balance_millions INTEGER        -- unpaid principal balance in millions
"""

import argparse
import sqlite3
from pathlib import Path


DATA = [
    # vintage_year, quarter_end (ISO date), balance_millions
    (2007, "2012-03-31", 100),  # Q1-2012 figure for 2007 vintage
    (2007, "2012-06-30", 182),  # Q2-2012 figure for 2007 vintage
]


def build_database(db_path: Path) -> None:
    """Create the SQLite DB at *db_path* and populate it with DATA."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vintage_year     INTEGER NOT NULL,
            quarter_end      TEXT    NOT NULL,
            balance_millions INTEGER NOT NULL
        );
        """
    )

    # Wipe any existing contents (useful if the generator is re-run)
    cur.execute("DELETE FROM repurchase_claims;")

    # Insert rows
    cur.executemany(
        "INSERT INTO repurchase_claims (vintage_year, quarter_end, balance_millions) VALUES (?,?,?);",
        DATA,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the mortgage-repurchase-claims task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
