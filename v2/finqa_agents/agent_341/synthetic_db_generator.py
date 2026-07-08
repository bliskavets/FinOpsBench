import sqlite3
import os
import sys
from argparse import ArgumentParser, Namespace

# Default path for the database file
DEFAULT_DB_PATH = "synthetic_finance.db"

# Data extracted from the scenario’s contractual-obligations table
CONTRACTUAL_OBLIGATIONS_DATA = [
    # category, total, 2012, 2013_2014, 2015_2016, 2017_beyond
    ("long-term debt", 1859, 29, 129, 396, 1305),
    ("interest payments on long-term debt", 854, 112, 219, 202, 321),
    ("operating leases", 124, 21, 32, 23, 48),
    ("purchase obligations", 2425, 1409, 763, 209, 44),
    ("other long-term liabilities", 587, 66, 96, 67, 358),
    ("total contractual obligations", 5849, 1637, 1239, 897, 2076),
]

def create_schema(conn: sqlite3.Connection):
    """Create database schema needed for the scenario."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE NOT NULL,
            total REAL NOT NULL,
            y2012 REAL NOT NULL,
            y2013_2014 REAL NOT NULL,
            y2015_2016 REAL NOT NULL,
            y2017_beyond REAL NOT NULL
        );
        """
    )
    # Helpful index for lookups by category
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_contractual_category ON contractual_obligations(category);"
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the contractual obligations data."""
    insert_sql = (
        "INSERT OR REPLACE INTO contractual_obligations "
        "(category, total, y2012, y2013_2014, y2015_2016, y2017_beyond) "
        "VALUES (?, ?, ?, ?, ?, ?);"
    )
    conn.executemany(insert_sql, CONTRACTUAL_OBLIGATIONS_DATA)
    conn.commit()


def generate_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    # Connect (this creates the file if it does not exist)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic finance database generated at: {db_path}")


def main(args: Namespace):
    db_path = args.output if args.output else DEFAULT_DB_PATH
    generate_database(db_path)


if __name__ == "__main__":
    parser = ArgumentParser(description="Generate a synthetic finance SQLite database for contractual obligations.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite database will be created.")
    main(parser.parse_args())
