import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop the table if it already exists to guarantee idempotency when the
    # generator is executed multiple times.
    cur.execute("DROP TABLE IF EXISTS matching_contributions")

    # A very small schema is sufficient for the first environment: one table that
    # stores the company 401(k) matching contributions by calendar year.
    cur.execute(
        """
        CREATE TABLE matching_contributions (
            year INTEGER PRIMARY KEY,
            amount INTEGER -- stored in whole dollars
        )
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required to answer the question, plus a
    small amount of harmless noise (the 2017 value)."""

    rows = [
        (2015, 550_000),  # from the scenario description
        (2016, 566_000),  # from the scenario description
        # An additional row that is *not* required to answer the question but
        # makes the table look slightly more realistic.
        (2017, 728_782),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO matching_contributions(year, amount) VALUES (?, ?)", rows
    )
    conn.commit()


def main(db_path: Path):
    # Ensure the parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be saved.",
    )
    args = parser.parse_args()

    main(Path(args.output))