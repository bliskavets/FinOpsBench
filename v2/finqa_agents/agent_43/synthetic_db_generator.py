import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script builds a *minimal* SQLite database that contains exactly the
pieces of data required to answer the question:

"How often did the firm post gains exceeding $200 million in 2012?"

We model the information with a single table `market_risk_gains` that holds, for
any (company, year) pair:
  • the total number of trading days analysed for that year, and
  • the number of those days on which gains exceeded the $200 million threshold.

The ratio of the second figure divided by the first yields the percentage we
are after.  The augmented version of the DB (created in a later step) will add
noise and extra tables; for now we keep things lean so that the basic tool-chain
works end-to-end.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop the table if it already exists to make the generator idempotent
    cur.execute("DROP TABLE IF EXISTS market_risk_gains")

    # Basic schema: one row per (company, year)
    cur.execute(
        """
        CREATE TABLE market_risk_gains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            total_trading_days INTEGER NOT NULL,
            gain_days_exceeding_200m INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the specific data needed for the task."""
    cur = conn.cursor()

    # Data source: scenario description in the prompt.
    # JPMorgan Chase & Co. – 2012: 8 days with >$200m gains out of 261 trading days.
    cur.execute(
        """
        INSERT INTO market_risk_gains (company, year, total_trading_days, gain_days_exceeding_200m)
        VALUES (?, ?, ?, ?)
        """,
        ("JPMorgan Chase & Co.", 2012, 261, 8),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the JPM question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
