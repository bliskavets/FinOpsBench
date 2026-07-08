import argparse
import os
import sqlite3

DEFAULT_DB_PATH = "synthetic_finance.db"

# Hard-coded synthetic data extracted from the original scenario.
FAIR_VALUE_DATA = [
    (2011, 22.78),
    (2012, 23.93),
    (2013, 19.47),
]

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the minimal schema required to answer the question."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fair_value_per_share (
            year INTEGER PRIMARY KEY,
            fair_value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the synthetic data rows into the table."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO fair_value_per_share (year, fair_value) VALUES (?, ?);",
        FAIR_VALUE_DATA,
    )
    conn.commit()


def generate_db(db_path: str) -> None:
    # Ensure the directory exists.
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the environment.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
