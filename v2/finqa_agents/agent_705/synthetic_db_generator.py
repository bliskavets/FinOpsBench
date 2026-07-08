import argparse
import sqlite3
import os


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def initialize_database(conn: sqlite3.Connection):
    """Create tables necessary for modelling ARS fair values."""
    cursor = conn.cursor()

    # Drop the table if it already exists to guarantee idempotency when re-running the script.
    cursor.execute("DROP TABLE IF EXISTS ars_fair_values;")

    cursor.execute(
        """
        CREATE TABLE ars_fair_values (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            fair_value_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_database(conn: sqlite3.Connection):
    """Insert the minimal data required for the question, plus a bit extra context."""
    cursor = conn.cursor()

    data = [
        # year, fair_value_millions
        (2008, 192.0),
        (2009, 180.0),
        (2010, 106.0),  # extra year to provide minor distraction / additional context
    ]

    cursor.executemany(
        "INSERT INTO ars_fair_values (year, fair_value_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite database modelling ARS fair values."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        initialize_database(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
