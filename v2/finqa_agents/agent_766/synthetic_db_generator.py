import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains only the
# information required to answer the target question:
#     "What was the average contingent rental amount (in millions) for the
#      three-year period (2008-2006)?"
#
# The schema is intentionally simple at this stage. It will be expanded in the
# augmented generator later in the pipeline to introduce additional complexity.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the necessary tables for the basic scenario."""
    cur = conn.cursor()

    # One table is enough for the basic case: each row = (year, category, amount)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_expenses (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the specific rows that are necessary to compute the answer."""
    cur = conn.cursor()

    # Contingent rental values extracted from the original statement (in millions)
    data = [
        (2008, "contingent rental", 22.0),
        (2007, "contingent rental", 33.0),
        (2006, "contingent rental", 28.0),
    ]

    # Insert rows (use REPLACE to keep script idempotent)
    cur.executemany(
        """INSERT OR REPLACE INTO rental_expenses (year, category, amount)
               VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the basic financial scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
