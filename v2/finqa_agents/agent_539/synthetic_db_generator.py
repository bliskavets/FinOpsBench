import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic database generator for the asbestos & environmental (A&E) reserves
# scenario.
# -----------------------------------------------------------------------------
# The database schema is intentionally kept minimal for the initial version:
#
# Table: reserve_amounts
#   id INTEGER PRIMARY KEY AUTOINCREMENT
#   metric TEXT                -- e.g., "incurred but not reported reserves"
#   year  INTEGER              -- calendar year the amount relates to (e.g., 2011)
#   amount REAL                -- numeric amount (in millions of dollars)
#   unit   TEXT                -- textual unit, kept for completeness ("USD millions")
#
# Only the rows strictly necessary to answer the target question are inserted
# (others will be introduced later in the augmented generator).
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reserve_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            unit TEXT DEFAULT 'USD millions'
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows needed for the initial environment."""
    cur = conn.cursor()

    # Data derived from the scenario's table (values are in millions of dollars)
    data = [
        ("incurred but not reported reserves", 2012, 177.1),
        ("incurred but not reported reserves", 2011, 210.9),
        ("incurred but not reported reserves", 2010, 264.4),
        ("net reserves", 2012, 425.7),
        ("net reserves", 2011, 480.2),
        ("net reserves", 2010, 532.9),
    ]

    cur.executemany(
        "INSERT INTO reserve_amounts (metric, year, amount) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_initial_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
