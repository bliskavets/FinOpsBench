import argparse
import sqlite3

# Synthetic Database Generator for Financial Metrics
# This script creates a minimal SQLite database that is sufficient to answer the
# question about the percentage increase in ``interest net of capitalized interest``
# between 2016 and 2017.

# The schema is intentionally small at this stage (Step-2).  It will be extended
# later in the augmented version.

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert only the rows that are strictly required to answer the question."""
    rows = [
        # metric, year, amount (in USD thousands, as per source table)
        (2017, "interest net of capitalized interest", 275305),
        (2016, "interest net of capitalized interest", 252030),
        (2015, "interest net of capitalized interest", 222088),
        # extra metric to make the table look realistic but not needed for answer
        (2017, "income taxes net of refunds received", 188946),
        (2016, "income taxes net of refunds received", -39293),
        (2015, "income taxes net of refunds received", 41108),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO financial_metrics (year, metric, amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()
    main(args.output)
