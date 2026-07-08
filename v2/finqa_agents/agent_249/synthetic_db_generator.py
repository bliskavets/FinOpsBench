import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create tables needed for the scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_type TEXT NOT NULL,
            noi INTEGER NOT NULL,
            number_of_properties INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data required to answer the question."""
    data = [
        ("triple-net", 967_084, 573),
        ("seniors housing operating", 880_026, 443),
        ("outpatient medical", 384_068, 270),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO property_summary (property_type, noi, number_of_properties) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def generate_database(db_path: str):
    """Main routine to generate the SQLite database."""
    # Ensure the parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite database file path")
    args = parser.parse_args()

    generate_database(args.output)
