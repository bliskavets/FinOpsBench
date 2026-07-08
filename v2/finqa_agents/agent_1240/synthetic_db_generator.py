import argparse
import sqlite3
import os


def create_tables(conn: sqlite3.Connection):
    """Create tables necessary for the question."""
    cursor = conn.cursor()
    # Single table holding all valuation figures for the Implex acquisition
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_items (
            item_name TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the database with only the rows required to answer the question.
    We keep extra rows as distrac­tors but only two — Goodwill and Net Assets
    — are required to compute the requested percentage.
    """
    cursor = conn.cursor()
    rows = [
        ("current assets", 23.1),
        ("property plant and equipment", 4.5),
        ("core technology", 3.6),
        ("developed technology", 103.9),
        ("other assets", 14.4),
        ("goodwill", 61.0),              # needed
        ("total assets acquired", 210.5),
        ("current liabilities", 14.1),
        ("deferred taxes", 43.3),
        ("total liabilities assumed", 57.4),
        ("net assets acquired", 153.1)    # needed
    ]
    cursor.executemany(
        "INSERT OR REPLACE INTO acquisition_items (item_name, amount_millions) VALUES (?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for acquisition example")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite db will be created")
    args = parser.parse_args()

    # Remove existing db so we always start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
