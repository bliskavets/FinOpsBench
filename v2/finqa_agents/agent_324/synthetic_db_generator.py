import argparse
import sqlite3
from datetime import datetime


def create_database(db_path: str):
    """Creates a minimal synthetic finance database containing company statistics.

    The schema is kept intentionally small for the initial environment and only
    includes the information required to compute the average number of shares
    per registered holder as of 2008-02-29.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table to hold company statistics by date (one row per date)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stat_date TEXT NOT NULL,          -- ISO date string (YYYY-MM-DD)
            outstanding_shares INTEGER NOT NULL,
            registered_holders INTEGER NOT NULL
        );
        """
    )

    # 2. Insert the one row we need for the task (values taken from scenario)
    cur.execute(
        """
        INSERT INTO company_stats (stat_date, outstanding_shares, registered_holders)
        VALUES (?, ?, ?);
        """,
        (
            "2008-02-29",  # February 29, 2008
            395_748_826,   # outstanding shares
            528            # registered holders
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
