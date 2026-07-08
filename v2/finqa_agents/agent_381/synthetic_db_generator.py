import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def initialize_schema(conn: sqlite3.Connection):
    """Create the schema needed to answer the question.

    We only need a single table that maps intangible asset categories to their weighted
    average useful lives (in years).
    """
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_category TEXT NOT NULL UNIQUE,
            useful_life_years REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the minimal seed data derived from the scenario into the database."""
    seed_rows = [
        ("purchased technology", 6),
        ("customer contracts and relationships", 10),
        ("trademarks", 7),  # <-- the row that will ultimately be used to compute the answer
        ("acquired rights to use technology", 9),
        ("localization", 1),
        ("other intangibles", 3),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO intangible_assets (asset_category, useful_life_years) VALUES (?, ?);",
        seed_rows,
    )
    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(output_path)
    try:
        initialize_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database with intangible asset useful-life data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    main(args.output)
