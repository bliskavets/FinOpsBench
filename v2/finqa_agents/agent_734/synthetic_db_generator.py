import sqlite3
import argparse
import os


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()
    # Simple table that stores viewing subscriber counts (in millions) for each Eurosport brand
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS network_viewing_subscribers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT UNIQUE NOT NULL,
            subscribers_million INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the core rows required to answer the question."""
    core_rows = [
        ("eurosport", 133),
        ("eurosport 2", 65),
        ("eurosportnews", 9),
    ]
    cur = conn.cursor()
    cur.executemany(
        """INSERT OR REPLACE INTO network_viewing_subscribers (brand, subscribers_million)
            VALUES (?, ?);""",
        core_rows,
    )
    conn.commit()


def main(output_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for the International Networks scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()
    main(args.output)
