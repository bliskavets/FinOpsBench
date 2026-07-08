import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the numbers required to
calculate the change in proceeds from new securitizations between 2007 and
2008.  We model only the essential slice of the real scenario – a single
table that stores, for each year, the proceeds (in billions of dollars) from
new securitizations of municipal bonds.

The generator can be invoked directly:
    python synthetic_db_generator.py --output synthetic_finance.db
By default the database file will be created in the current working
directory.  Any existing file with the same name will be overwritten.
"""

def create_connection(db_path: Path):
    """Create a SQLite connection (and the file if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the schema needed for the task."""
    cursor = conn.cursor()
    # Simple lookup table keyed by year.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS municipal_bond_securitizations (
            year INTEGER PRIMARY KEY,
            proceeds_new_securitizations_billion REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that mirror the numbers in the scenario."""
    cursor = conn.cursor()

    # Remove any existing rows to allow idempotent re-runs.
    cursor.execute("DELETE FROM municipal_bond_securitizations;")

    data = [
        # year, proceeds (in billions)
        (2006, 20.14),   # the scenario text shows "2014"; we interpret as 20.14
        (2007, 10.5),
        (2008, 1.2),
    ]
    cursor.executemany(
        "INSERT INTO municipal_bond_securitizations (year, proceeds_new_securitizations_billion) VALUES (?, ?);",
        data,
    )
    conn.commit()


def build_database(db_path: Path):
    conn = create_connection(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output.resolve()}")


if __name__ == "__main__":
    main()
