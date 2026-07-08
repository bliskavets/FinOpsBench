import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB generator (initial version)
---------------------------------------
This script creates the **minimal** SQLite schema required to answer the
question:
    "What was the sum of total expense for the supplemental plan from 2008 to 2010?"

For the initial environment we only model the data that is strictly
necessary: the yearly expense amounts of the supplemental plan for the
years 2008, 2009 and 2010 (values expressed in millions of USD as in the
source scenario).
"""

def build_database(db_path: Path):
    # Connect (this will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Create schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS supplemental_plan_expenses (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Seed data (in millions)
    # ------------------------------------------------------------------
    seed_rows = [
        (2008, 1.3),
        (2009, 0.7),
        (2010, 0.9),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO supplemental_plan_expenses (year, amount_million) VALUES (?, ?);",
        seed_rows,
    )

    # Finalise
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB (initial version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()