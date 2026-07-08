import argparse
import sqlite3
from pathlib import Path

def create_connection(db_file: str):
    """ create a database connection to the SQLite database """
    conn = sqlite3.connect(db_file)
    return conn


def create_tables(conn: sqlite3.Connection):
    """ create the tables necessary for answering the question """

    create_foreign_assets_table = """
        CREATE TABLE IF NOT EXISTS foreign_currency_net_assets (
            year INTEGER PRIMARY KEY,
            fair_value_millions REAL NOT NULL,
            percentage_of_total REAL NOT NULL
        );
    """

    conn.execute(create_foreign_assets_table)
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Insert synthetic data needed to answer the question."""

    data = [
        (2008, 1127.0, 7.8),  # fair value in millions, percentage of total net assets
        (2007, 1651.0, 9.9)
    ]

    insert_stmt = "INSERT OR REPLACE INTO foreign_currency_net_assets (year, fair_value_millions, percentage_of_total) VALUES (?, ?, ?);"

    conn.executemany(insert_stmt, data)
    conn.commit()


def build_database(db_path: str):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    create_tables(conn)
    populate_tables(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for foreign currency exposure question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()