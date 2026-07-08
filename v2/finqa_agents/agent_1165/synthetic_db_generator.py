import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic Database Generator (initial version)
# --------------------------------------------------------------------------------------
# This script creates an SQLite database that contains the exact information necessary
# to compute the percentage change in the risk-free rate of return from 2009 to 2010.
# The structure is intentionally simple at this stage – it will be augmented later to
# add more complexity and potential pitfalls for an agent.
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()

    # Store yearly risk-free rates as decimal percentages (e.g. 2.7 for 2.7%)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS risk_free_rates (
            year INTEGER PRIMARY KEY,
            rate REAL NOT NULL -- percentage value, NOT fractions (2.7 means 2.7%)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the concrete values taken from the scenario/table."""
    cur = conn.cursor()

    data = [
        (2008, 3.2),
        (2009, 2.5),
        (2010, 2.7),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO risk_free_rates (year, rate) VALUES (?, ?);",
        data,
    )
    conn.commit()


def generate_database(output_path: Path):
    """Create and populate the SQLite database at the given path."""
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    # Ensure parent directory exists if the user supplied nested path
    output_path.parent.mkdir(parents=True, exist_ok=True)

    generate_database(output_path)


if __name__ == "__main__":
    main()
