import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Creates a synthetic sqlite database with purchase consideration data needed for the task."""

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if exists for idempotency
    cur.execute("DROP TABLE IF EXISTS purchase_consideration_items;")

    # Create table
    cur.execute(
        """
        CREATE TABLE purchase_consideration_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL UNIQUE,
            amount_millions REAL NOT NULL -- amounts are stored in millions of USD
        );
        """
    )

    # Insert the rows required to answer the question plus a couple of distractors
    data = [
        ("visa inc . common stock", 17935.0),
        ("visa europe put option", 346.0),
        ("liability under framework agreement", 132.0),
        ("total purchase consideration", 18413.0)
    ]
    cur.executemany(
        "INSERT INTO purchase_consideration_items (item_name, amount_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Visa purchase consideration scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be saved.",
    )

    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
