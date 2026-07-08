import argparse
import os
import sqlite3


UNDISTRIBUTED_EARNINGS_DATA = [
    # year, earnings_in_millions
    (2010, 386.5),
    (2011, 416.4),
    (2012, 492.2),
]


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Simple table that stores one record per fiscal year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS undistributed_earnings (
            year INTEGER PRIMARY KEY,
            earnings_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # remove any pre-existing data to make the generator idempotent
    cur.execute("DELETE FROM undistributed_earnings;")
    cur.executemany(
        "INSERT INTO undistributed_earnings (year, earnings_million) VALUES (?, ?);",
        UNDISTRIBUTED_EARNINGS_DATA,
    )
    conn.commit()


def generate_database(path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    try:
        build_schema(conn)
        populate_initial_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
