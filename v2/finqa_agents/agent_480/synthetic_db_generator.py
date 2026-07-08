import argparse
import os
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create SQLite database and populate with synthetic impairment data."""
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Delete existing DB for a fresh start (helpful for repeated runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table that stores carrying value and impairment expense per facility
    cur.execute(
        """
        CREATE TABLE asset_impairments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name TEXT NOT NULL,
            region TEXT,
            carrying_value_million REAL NOT NULL,
            impairment_expense_million REAL NOT NULL,
            fiscal_year INTEGER NOT NULL
        );
        """
    )

    # Insert synthetic rows (one truthful row + a few distractors)
    rows = [
        # Truthful row needed to answer the question
        (
            "Huntington Beach",  # facility_name
            "North America",     # region
            288.0,               # carrying_value_million
            200.0,               # impairment_expense_million
            2010                 # fiscal_year
        ),
        # Additional unrelated/distractor rows
        ("Tisza II", "Europe", 160.0, 85.0, 2010),
        ("Deepwater", "North America", 300.0, 79.0, 2010),
        ("Kelanitissa", "Asia", 66.0, 24.0, 2010)
    ]

    cur.executemany(
        """INSERT INTO asset_impairments (
               facility_name, region, carrying_value_million,
               impairment_expense_million, fiscal_year)
           VALUES (?,?,?,?,?);""",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
