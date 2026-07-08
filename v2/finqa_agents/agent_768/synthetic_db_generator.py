import argparse
import sqlite3
import os


def create_connection(db_path: str):
    """Create a database connection to the SQLite database
    specified by db_path. If the file already exists, it will be
    overwritten to guarantee a clean deterministic state.
    """
    # Remove existing DB to start from a clean slate (idempotent generator)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE earnings_per_share (
            year INTEGER PRIMARY KEY,
            eps_basic REAL NOT NULL,
            eps_diluted REAL NOT NULL,
            shares_basic REAL NOT NULL,      -- in millions
            shares_diluted REAL NOT NULL     -- in millions
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic—but task-faithful—data covering 2006-2008."""
    data = [
        # year, eps_basic, eps_diluted, shares_basic, shares_diluted
        (2006, 8.89, 8.69, 308.8, 315.9),
        (2007, 9.32, 9.24, 316.3, 319.1),
        (2008, -8.99, -8.99, 306.7, 306.7),
    ]

    conn.executemany(
        """INSERT INTO earnings_per_share
               (year, eps_basic, eps_diluted, shares_basic, shares_diluted)
               VALUES (?, ?, ?, ?, ?);""",
        data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
