import argparse
import sqlite3
import os

def create_connection(db_file: str):
    """ create a database connection to a SQLite database """
    conn = sqlite3.connect(db_file)
    return conn


def init_db(conn: sqlite3.Connection):
    """Create tables required for the scenario."""
    cur = conn.cursor()

    # Table to store pension plan asset allocation percentages by year and asset class.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pension_asset_allocations (
            year INTEGER NOT NULL,
            asset_class TEXT NOT NULL,
            percent REAL NOT NULL,
            PRIMARY KEY (year, asset_class)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic data necessary to answer the question."""
    data = [
        # 2018 data
        (2018, "equity securities", 34.0),
        (2018, "debt securities", 49.0),
        (2018, "other", 17.0),

        # 2017 data
        (2017, "equity securities", 55.0),
        (2017, "debt securities", 28.0),
        (2017, "other", 17.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO pension_asset_allocations (year, asset_class, percent)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main(output_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = create_connection(output_path)
    try:
        init_db(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output path for the SQLite DB file.")
    args = parser.parse_args()
    main(args.output)
