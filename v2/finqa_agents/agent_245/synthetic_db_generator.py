import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: Path):
    """Create a DB connection to a SQLite database located at db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the tables needed for the scenario."""
    create_purchase_periods = """
        CREATE TABLE IF NOT EXISTS purchase_periods (
            id INTEGER PRIMARY KEY,
            period_start DATE NOT NULL,
            period_end   DATE NOT NULL,
            shares_purchased_public_programs INTEGER NOT NULL
        );
    """
    conn.execute(create_purchase_periods)
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that will be required to answer the question."""

    # Data derived from the scenario table
    data_rows = [
        (1, "2006-10-01", "2006-10-28", 0),
        (2, "2006-10-29", "2006-11-25", 15_613_158),
        (3, "2006-11-26", "2006-12-31", 16_425_602),
    ]

    insert_sql = "INSERT INTO purchase_periods (id, period_start, period_end, shares_purchased_public_programs) VALUES (?, ?, ?, ?);"
    conn.executemany(insert_sql, data_rows)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be generated.")
    args = parser.parse_args()

    db_path = Path(args.output)

    # Remove existing DB if it exists to start fresh.
    if db_path.exists():
        db_path.unlink()

    conn = create_connection(db_path)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()