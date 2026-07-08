import argparse
import os
import sqlite3
from pathlib import Path

# Default RSU fair-value data extracted from the scenario description.
# These are the only figures needed to answer the target question, but nothing
# prevents adding more rows later.
RSU_FAIR_VALUES = [
    (2016, 71.46),
    (2017, 72.47),
    (2018, 70.95),
]

def create_connection(db_file: str):
    """Create a SQLite database connection (and the file itself if it does not exist)."""
    # Ensure the parent directory exists
    Path(db_file).expanduser().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_file)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the schema for storing RSU fair-value information."""
    cur = conn.cursor()

    # Drop the table if it exists to guarantee idempotency.
    cur.execute("DROP TABLE IF EXISTS rsu_fair_values;")

    # Main table: one row per year, storing the fair value (weighted-average grant-date fair value)
    cur.execute(
        """
        CREATE TABLE rsu_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the rsu_fair_values table with the hard-coded synthetic data."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO rsu_fair_values (year, fair_value) VALUES (?, ?);",
        RSU_FAIR_VALUES,
    )
    conn.commit()


def main(output_path: str):
    # Remove an already existing DB to start clean (useful when the generator is re-run)
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = create_connection(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for RSU fair values question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
