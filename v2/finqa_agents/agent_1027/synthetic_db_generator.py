import argparse
import os
import sqlite3
from datetime import datetime


def create_connection(db_path: str):
    """Create a SQLite connection (and database file) located at db_path."""
    if os.path.exists(db_path):
        # Overwrite existing database to ensure clean deterministic content
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the tables needed for the scenario."""
    cur = conn.cursor()

    # Table capturing mortgage-servicing-rights (MSR) fair values by year.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS msr_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value_millions INTEGER NOT NULL
        );
        """
    )

    # You can imagine many more tables in a real 10-K filing, but for the core
    # question we need just this one. Additional complexity will be introduced
    # in the augmented generator.
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that are actually required to answer the question."""
    cur = conn.cursor()

    # Core data necessary to compute the average fair value for 2010 and 2011.
    msr_values = [
        (2010, 1033),  # dollars in millions
        (2011, 647),
    ]

    # Insert core rows
    cur.executemany("INSERT INTO msr_fair_values (year, fair_value_millions) VALUES (?, ?);", msr_values)

    conn.commit()


def main(output_path: str):
    conn = create_connection(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the MSR fair value scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    start_time = datetime.utcnow()
    main(args.output)
    end_time = datetime.utcnow()
    duration = (end_time - start_time).total_seconds()
    print(f"Synthetic database generated at {args.output} (took {duration:.2f}s)")