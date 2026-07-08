import argparse
import os
import sqlite3
from datetime import date


def create_schema(conn):
    cur = conn.cursor()
    # Single table sufficient for the basic environment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fair_value_impacts (
            instrument TEXT NOT NULL,
            impact_date TEXT NOT NULL,   -- stored as ISO date string YYYY-MM-DD
            impact_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn):
    cur = conn.cursor()

    # Core data needed to answer the question (May-28-2006)
    core_rows = [
        ("interest rate instruments",  "2006-05-28", 8.0),
        ("foreign currency instruments", "2006-05-28", 2.0),
        ("commodity instruments", "2006-05-28", 2.0),
        ("equity instruments", "2006-05-28", 1.0),
    ]

    # A few distractor rows that are *not* needed for the current question but
    # represent other figures mentioned in the narrative. Including them makes
    # simple full-table scans less obviously correct and prepares the ground
    # for a richer augmented environment later.
    distractor_rows = [
        ("interest rate instruments",  "2005-05-29", 18.0),
        ("interest rate instruments",  "2006-06-01", 10.0),  # average during FY2006
        ("foreign currency instruments", "2005-05-29", 1.0),
        ("foreign currency instruments", "2006-06-01", 1.0),
        ("commodity instruments", "2005-05-29", 1.0),
        ("commodity instruments", "2006-06-01", 2.0),
        ("equity instruments", "2005-05-29", 2013.0),  # noisy outlier from narrative typo
        ("equity instruments", "2006-06-01", 1.0),
    ]

    cur.executemany(
        "INSERT INTO fair_value_impacts (instrument, impact_date, impact_millions) VALUES (?, ?, ?);",
        core_rows + distractor_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Remove old DB if it exists so the script is idempotent
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()