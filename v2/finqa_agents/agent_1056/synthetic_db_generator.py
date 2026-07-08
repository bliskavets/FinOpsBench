import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: Path):
    """Create a SQLite connection to the database file."""
    conn = sqlite3.connect(db_path)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the schema needed for the synthetic scenario."""
    cur = conn.cursor()
    # Drop the table if it already exists to ensure idempotency
    cur.execute("DROP TABLE IF EXISTS intangible_assets;")
    # Main table that stores each intangible asset category and its weighted average useful life
    cur.execute(
        """
        CREATE TABLE intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name TEXT NOT NULL UNIQUE,
            useful_life_years REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that mirror the figures mentioned in the scenario."""
    data = [
        ("purchased technology", 6),
        ("customer contracts and relationships", 10),
        ("trademarks", 8),
        ("acquired rights to use technology", 8),
        ("localization", 1),
        ("other intangibles", 3),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO intangible_assets (asset_name, useful_life_years) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main(output_file: str):
    # Ensure parent directory exists
    db_path = Path(output_file)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    try:
        init_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for intangible assets.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
