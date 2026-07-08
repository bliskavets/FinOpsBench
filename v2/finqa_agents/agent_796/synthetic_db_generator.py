import argparse
import sqlite3
from pathlib import Path


def create_tables(conn: sqlite3.Connection):
    """Create the tables needed to model the share-repurchase scenario."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period TEXT NOT NULL,          -- e.g. "October 1-31 2016"
            shares_purchased INTEGER NOT NULL,
            average_price REAL NOT NULL    -- average price paid per share in USD
        );
        """
    )
    conn.commit()


def seed_sample_data(conn: sqlite3.Connection):
    """Insert the three months of 2016 repurchase activity needed for the question."""
    data = [
        ("October 1-31 2016", 2_099_169, 22.28),
        ("November 1-30 2016", 1_454_402, 22.79),
        ("December 1-31 2016", 1_269_449, 23.93),
    ]

    conn.executemany(
        """
        INSERT INTO share_repurchases (period, shares_purchased, average_price)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    # Ensure the directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))

    create_tables(conn)
    seed_sample_data(conn)

    conn.close()


if __name__ == "__main__":
    main()