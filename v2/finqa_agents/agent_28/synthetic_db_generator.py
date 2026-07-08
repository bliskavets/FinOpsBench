import argparse
import os
import sqlite3
from pathlib import Path


def create_connection(db_file: str):
    """Create a database connection to the SQLite database."""
    conn = sqlite3.connect(db_file)
    return conn


def initialise_schema(conn: sqlite3.Connection):
    """Create tables required for the scenario inside the provided connection."""
    cursor = conn.cursor()

    # Drop table if it already exists (idempotent generator)
    cursor.execute("DROP TABLE IF EXISTS bonds")

    # Basic bonds table where each record represents one industrial revenue bond
    cursor.execute(
        """
        CREATE TABLE bonds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            bond_term_years INTEGER NOT NULL,
            authorized_amount_million REAL NOT NULL,
            drawn_amount_million REAL NOT NULL
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data that mirrors the information from the scenario."""
    cursor = conn.cursor()
    bonds_data = [
        (
            "franklin kentucky distribution center",
            30,
            54.0,
            51.8,
        ),
        (
            "macon georgia distribution center",
            15,
            58.0,
            49.9,
        ),
        (
            "brentwood tennessee store support center",
            10,
            78.0,
            75.3,
        ),
    ]

    cursor.executemany(
        """
        INSERT INTO bonds (location, bond_term_years, authorized_amount_million, drawn_amount_million)
        VALUES (?, ?, ?, ?)
        """,
        bonds_data,
    )

    conn.commit()


def main(db_path: str):
    """Generate a synthetic SQLite database adequate for the financial scenario."""
    # Ensure parent directories exist
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB to get a fresh build (useful for repeatability)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = create_connection(db_path)
    try:
        initialise_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
