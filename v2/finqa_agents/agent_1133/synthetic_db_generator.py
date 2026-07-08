import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the scenario.

    A single table stores different classes of real-estate related
    investment amounts that appeared in the disclosure.
    """
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS real_estate_investments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category    TEXT NOT NULL UNIQUE,
            amount      INTEGER NOT NULL              -- stored in thousands USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that reflect the disclosure figures."""
    rows = [
        ("operating rental properties", 176_038),
        ("undeveloped land",            6_500),
        ("construction in progress",    8_250),   # extra, irrelevant to the answer
        ("lease related intangibles",  24_350),   # extra
        ("total real estate investments", 182_538),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO real_estate_investments (category, amount) VALUES (?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Duke Realty question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to create / overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Remove any pre-existing db so that re-runs are idempotent
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


if __name__ == "__main__":
    main()