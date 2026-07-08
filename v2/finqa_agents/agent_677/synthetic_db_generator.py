import argparse
import sqlite3
from datetime import date

"""
This script creates a **minimal** SQLite database that contains exactly the
information required to compute the number of shares (in millions) that were
entitled to receive the dividend declared on October 29 2015.  The only thing an
agent ultimately needs from the database is:

1. The cash dividend per share that was declared.
2. The aggregate cash amount of that dividend.

These two items live in the single table `dividends`.  Additional rows are
inserted just to make the table look realistic, but they are *not* necessary to
answer the target question.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the schema needed for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            declaration_date DATE    NOT NULL,
            record_date      DATE    NOT NULL,
            payment_date     DATE    NOT NULL,
            per_share        REAL    NOT NULL,   -- USD per share
            aggregate_mln    REAL    NOT NULL    -- Total cash outflow in millions USD
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    """Insert minimal but sufficient sample data."""
    rows = [
        # Irrelevant historic dividend (noise)
        (date(2014, 10, 30), date(2014, 12, 30), date(2015, 1, 30), 0.27, 40.0),
        # Dividend relevant to the question
        (date(2015, 10, 29), date(2015, 12, 30), date(2016, 1, 29), 0.29, 43.0),
        # Another irrelevant dividend after the studied period (noise)
        (date(2016, 4, 28),  date(2016, 6, 30),  date(2016, 7, 29), 0.30, 44.5),
    ]
    conn.executemany(
        """
        INSERT INTO dividends (
            declaration_date,
            record_date,
            payment_date,
            per_share,
            aggregate_mln
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"Synthetic database created at {args.output} ✅")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
