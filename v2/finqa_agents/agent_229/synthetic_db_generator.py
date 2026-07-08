#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains exactly the information
required to compute the   percentage change in the allowance for
uncollectible accounts from year-end 2003 to 2004.

Schema (initial version)
------------------------
allowance_summary
    year                INTEGER PRIMARY KEY
    allowance_eoy_usd   REAL            -- allowance at year-end in USD

Only three rows are populated (2003-2005) because the task only needs
2003 and 2004, but adding 2005 makes the data look slightly more
realistic while still being minimal.

The script is runnable:
    python synthetic_db_generator.py --output synthetic_finance.db
"""
import argparse
import sqlite3
from pathlib import Path

# Hard-coded synthetic values derived from the scenario table
DATA = [
    (2003, 607.0),
    (2004, 462.0),
    (2005, 343.0),
]

def build_database(db_path: Path) -> None:
    """Create the SQLite DB and populate it with the synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS allowance_summary")

    # Create schema
    cur.execute(
        """
        CREATE TABLE allowance_summary (
            year INTEGER PRIMARY KEY,
            allowance_eoy_usd REAL NOT NULL
        )
        """
    )

    # Insert synthetic rows
    cur.executemany(
        "INSERT INTO allowance_summary (year, allowance_eoy_usd) VALUES (?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the finance scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)

if __name__ == "__main__":
    main()
