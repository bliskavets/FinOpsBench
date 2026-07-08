import argparse
import sqlite3
import os

# Values extracted from the scenario table
STAFF_DATA = [
    (2011, 33300),
    (2012, 32400),
    (2013, 32900)
]


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def generate_schema(conn: sqlite3.Connection):
    """Create the schema needed for the question."""
    cur = conn.cursor()

    # Drop the table if it exists for idempotency
    cur.execute("DROP TABLE IF EXISTS staff_numbers")

    # Simple schema with year and staff count
    cur.execute(
        """
        CREATE TABLE staff_numbers (
            year INTEGER PRIMARY KEY,
            staff_count INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows into the table."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO staff_numbers (year, staff_count) VALUES (?, ?)",
        STAFF_DATA
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for percentage staff change question")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be stored",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        generate_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()