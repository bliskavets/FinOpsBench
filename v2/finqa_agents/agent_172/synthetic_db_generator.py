import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: Path):
    """Create a database connection to the SQLite database specified by db_path"""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the necessary tables for the synthetic financial database."""
    cursor = conn.cursor()

    # Table holding operating income for each segment by year (values stored in thousands of dollars)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_operating_income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            operating_income_thousands REAL NOT NULL
        );
        """
    )

    # Table explicitly storing the consolidated total operating income per year (also in thousands)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS total_operating_income (
            year INTEGER PRIMARY KEY,
            total_income_thousands REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Populate the tables with the minimal data required for the question."""
    cursor = conn.cursor()

    # 2016 segment operating income (in thousands)
    data_2016 = [
        ("north america", 2016, 408_424),
        ("emea", 2016, 11_420),
        ("asia-pacific", 2016, 68_338),
        ("latin america", 2016, -33_891),
        ("connected fitness", 2016, -36_820),
    ]

    cursor.executemany(
        "INSERT INTO segment_operating_income (segment, year, operating_income_thousands) VALUES (?, ?, ?);",
        data_2016,
    )

    # Consolidated total for 2016 (in thousands)
    cursor.execute(
        "INSERT OR REPLACE INTO total_operating_income (year, total_income_thousands) VALUES (?, ?);",
        (2016, 417_471),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic financial SQLite database for the environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite database will be stored.")
    args = parser.parse_args()

    db_path = Path(args.output)

    # Ensure parent directories exist
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)

    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()