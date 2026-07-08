import sqlite3
import argparse
import os


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required to answer the question."""
    cur = conn.cursor()

    # Table that stores the restructuring & integration charges for each year (in million USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS restructuring_integration_charges (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    # Generic table holding various per-year financial metrics (so that the DB can be
    # later extended without touching the schema).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the rows that are strictly required to compute the answer."""
    cur = conn.cursor()

    # The narrative says: 2009 → 63.2 million, 2010 → 11.4 million
    cur.executemany(
        "INSERT OR REPLACE INTO restructuring_integration_charges (year, amount_million) VALUES (?, ?);",
        [
            (2009, 63.2),
            (2010, 11.4),
        ],
    )

    # From the table snippet we know that diluted EPS for 2008 is 0.75
    cur.execute(
        "INSERT OR REPLACE INTO financial_metrics (year, metric, value) VALUES (?, ?, ?);",
        (2008, "diluted_earnings_per_share", 0.75),
    )

    conn.commit()


def main(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the generated sqlite database should be stored",
    )
    args = parser.parse_args()

    main(args.output)
