import argparse
import sqlite3
import os


def create_connection(db_file: str):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file)
    except sqlite3.Error as e:
        raise RuntimeError(f"Unable to connect to database {db_file}: {e}")
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the problem."""
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS entity_prices (
            entity TEXT NOT NULL,
            year   INTEGER NOT NULL,
            value  REAL NOT NULL,
            PRIMARY KEY (entity, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the exact figures needed to solve the task."""
    data = [
        ("jpmorgan_chase", 2017, 203.07),
        ("jpmorgan_chase", 2018, 189.57),
        ("s&p_500_index", 2017, 157.17),
        ("s&p_500_index", 2018, 150.27),
    ]

    cursor = conn.cursor()
    cursor.executemany(
        """
        INSERT OR REPLACE INTO entity_prices (entity, year, value)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database to create")
    args = parser.parse_args()

    # Ensure directory for output exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
