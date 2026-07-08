import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the scenario."""
    cur = conn.cursor()
    # Table storing yearly share-repurchase statistics
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            year INTEGER PRIMARY KEY,
            total_cost_usd REAL,
            total_shares_thousand REAL,
            avg_price_per_share REAL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the rows that are needed to answer the question."""
    rows = [
        # year, total_cost_usd (thousand USD), total_shares_thousand, avg_price_per_share (USD)
        (2007, 1_355_000, 16336.1, 82.95),
        (2008, 1_818_841, 21064.7, 86.35),
        (2009,   500_097,  7825.0, 63.91),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO share_repurchases
        (year, total_cost_usd, total_shares_thousand, avg_price_per_share)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for share-repurchase scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    # Remove existing file if present to get a fresh DB each time
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
