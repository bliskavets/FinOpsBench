import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Simple table capturing the purchase allocation line items for an acquisition.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_allocation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            -- store raw amount exactly as it appears in the note (already sign-adjusted, in thousands)
            amount INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data taken from the scenario table (amounts are expressed in thousands)
    rows = [
        ("cash paid", 543437),
        ("fair value of assumed equity awards allocated to purchase consideration", 6797),
        ("total purchase consideration", 550234),
        ("goodwill", 316263),
        ("identifiable intangibles assets acquired", 184300),
        ("cash and other assets acquired", 116265),
        ("debt and liabilities assumed", -66594),  # negative value retained for completeness
        ("total purchase allocation", 550234),
    ]

    cur.executemany(
        "INSERT INTO purchase_allocation (description, amount) VALUES (?, ?)", rows
    )
    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    main(args.output)
