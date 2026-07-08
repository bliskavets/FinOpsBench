import argparse
import os
import sqlite3
from pathlib import Path


EXECUTIVES_2008 = [
    ("j . wayne leonard", 2008, 175_000),
    ("leo p . denault", 2008, 50_000),
    ("richard j . smith", 2008, 35_000),
    ("e . renae conley", 2008, 15_600),
    ("hugh t . mcdonald", 2008, 7_000),
    ("haley fisackerly", 2008, 5_000),
    ("joseph f . domino", 2008, 7_000),
    ("roderick k . west", 2008, 8_000),
    ("theodore h . bunting jr .", 2008, 18_000),
    ("carolyn shanks", 2008, 7_000),
]

# Add a handful of irrelevant historical rows to make the DB look less trivial.
EXECUTIVES_2007 = [
    ("j . wayne leonard", 2007, 180_000),
    ("leo p . denault", 2007, 55_000),
    ("richard j . smith", 2007, 32_500),
]

OPTION_PRICING = [
    (2006, 95.50),
    (2007, 102.30),
    (2008, 108.20),  # <-- relevant price for the question
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if exist for idempotency
    cur.execute("DROP TABLE IF EXISTS stock_option_grants")
    cur.execute("DROP TABLE IF EXISTS option_pricing")

    cur.execute(
        """
        CREATE TABLE stock_option_grants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            executive_name TEXT NOT NULL,
            grant_year INTEGER NOT NULL,
            options_granted INTEGER NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE option_pricing (
            grant_year INTEGER PRIMARY KEY,
            exercise_price REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO stock_option_grants (executive_name, grant_year, options_granted) VALUES (?, ?, ?)",
        EXECUTIVES_2008 + EXECUTIVES_2007,
    )
    cur.executemany(
        "INSERT INTO option_pricing (grant_year, exercise_price) VALUES (?, ?)",
        OPTION_PRICING,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for stock option analysis.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    output_path = Path(args.output)
    if output_path.exists():
        output_path.unlink()  # remove old file for a clean build

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()