import argparse
import sqlite3
import os
from datetime import datetime


def create_database(db_path: str):
    """Create a minimal SQLite database holding the data needed to compute
    the 2011 change in non-vested incentive/performance unit shares.
    """

    # Remove existing database to start from a clean slate (idempotent runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table for the task
    cur.execute(
        """
        CREATE TABLE nonvested_incentive_performance_shares (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date   TEXT    NOT NULL,   -- ISO date, e.g. 2011-12-31
            share_count   INTEGER NOT NULL    -- Shares in thousands
        )
        """
    )

    # Insert the two snapshot rows that matter for the computation
    data = [
        ("2010-12-31", 363),   # Beginning of period snapshot (shares in thousands)
        ("2011-12-31", 830)    # End of period snapshot (shares in thousands)
    ]

    cur.executemany(
        "INSERT INTO nonvested_incentive_performance_shares (report_date, share_count) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)
