import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic database generator (base version)
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains just enough data
# to compute the ratio of assets to obligations of the COMEX Members 2019
# Recognition and Retention Plan (MRRP) for the year 2012.  
# The schema purposefully stays extremely small at this stage – complexity will
# be added later in the augmented version of the environment.
# -----------------------------------------------------------------------------


def create_schema(connection: sqlite3.Connection) -> None:
    """Create the database schema needed for the task."""
    cur = connection.cursor()

    # A single table that stores the yearly asset and obligation figures for
    # the MRRP.  All monetary values are expressed in millions of USD.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mrrp_financials (
            year INTEGER NOT NULL,
            obligation REAL NOT NULL,   -- obligation at 31-Dec of that year
            assets     REAL NOT NULL,   -- fair value of assets allocated to plan
            PRIMARY KEY (year)
        );
        """
    )
    connection.commit()


def populate_base_data(connection: sqlite3.Connection) -> None:
    """Insert the minimal rows required to answer the question."""
    cur = connection.cursor()

    rows = [
        # year, obligation, assets  (all numbers are in millions USD)
        (2011, 21.6, 17.7),
        (2012, 22.7, 18.4),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO mrrp_financials (year, obligation, assets) VALUES (?, ?, ?);",
        rows,
    )
    connection.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for MRRP question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Create and populate database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_base_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()