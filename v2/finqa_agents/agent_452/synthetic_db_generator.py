import argparse
import sqlite3
from pathlib import Path
from datetime import datetime

def create_connection(db_path: Path):
    """Create a database connection to the SQLite database."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the tables necessary for this scenario."""
    cur = conn.cursor()

    # Table capturing the key figures needed to compute the recognised cost
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rsu_unrecognized_cost (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date          TEXT    NOT NULL,   -- ISO date string (YYYY-MM-DD)
            total_unrecognized_million   REAL NOT NULL,   -- $ millions
            remaining_life_years         REAL NOT NULL    -- weighted-average remaining life
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert synthetic rows into the database."""
    cur = conn.cursor()

    # Remove any existing rows to keep generator idempotent
    cur.execute("DELETE FROM rsu_unrecognized_cost;")

    # Primary row (the one required to answer the question)
    cur.execute(
        """
        INSERT INTO rsu_unrecognized_cost (as_of_date, total_unrecognized_million, remaining_life_years)
        VALUES (?, ?, ?);
        """,
        ("2017-12-31", 6.0, 1.5),
    )

    # Additional decoy rows (not needed to answer but add realism)
    decoy_rows = [
        ("2016-12-31", 5.0, 2.0),
        ("2015-12-31", 7.5, 1.8),
    ]
    cur.executemany(
        "INSERT INTO rsu_unrecognized_cost (as_of_date, total_unrecognized_million, remaining_life_years) VALUES (?, ?, ?);",
        decoy_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for RSU scenario.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_seed_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
