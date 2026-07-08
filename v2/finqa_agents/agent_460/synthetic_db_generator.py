import argparse
import os
import sqlite3
from typing import List, Tuple

def create_schema(conn: sqlite3.Connection):
    """Create database schema necessary for the task."""
    cur = conn.cursor()
    # Table that stores various property & equipment balances by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows required to answer the question.
    We add some extra, irrelevant rows as well so that the database does not look trivial.
    """
    rows: List[Tuple[str, int, int]] = [
        # Core rows needed for the answer
        ("accumulated_depreciation_and_amortization", 2005, -1279049),
        ("accumulated_depreciation_and_amortization", 2004, -996973),
        # Irrelevant rows (noise)
        ("towers", 2005, 4134155),
        ("towers", 2004, 2788162),
        ("equipment", 2005, 167504),
        ("equipment", 2004, 115244),
        ("buildings_and_improvements", 2005, 184951),
        ("buildings_and_improvements", 2004, 162120),
        ("land_and_improvements", 2005, 215974),
        ("land_and_improvements", 2004, 176937),
        ("construction_in_progress", 2005, 36991),
        ("construction_in_progress", 2004, 27866),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO property_equipment (category, fiscal_year, amount)
                VALUES (?, ?, ?)""",
        rows,
    )
    conn.commit()


def generate_database(path: str):
    # Remove existing database if it exists to ensure idempotency
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic Finance DB Generator")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored"
    )
    args = parser.parse_args()
    generate_database(args.output)


if __name__ == "__main__":
    main()
