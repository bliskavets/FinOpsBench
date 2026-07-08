import argparse
import sqlite3
import os

# ------------------------------
# Synthetic DB Generator (step 2)
# ------------------------------
# This script builds the **minimal** SQLite schema and data required to
# answer the question:
#   "In 2009 what was the percent of the long-term debt obligations of the total contractual obligations?"
#
# The information needed boils down to two numeric values for 2009:
#   • long-term debt obligations  ->  88 472 (USD millions)
#   • total contractual obligations -> 130 377 (USD millions)
#
# We model a single table "contractual_obligations" with columns
# (obligation_type TEXT, year INTEGER, amount REAL).
# Only the rows required for the computation are inserted at this step.
# More data / tables will be introduced in the augmented generator.
# --------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL  -- stored in millions of USD
        );
        """
    )
    conn.commit()


def populate_base_data(conn: sqlite3.Connection):
    """Insert only the rows strictly necessary for the base task."""
    data = [
        ("long-term debt obligations", 2009, 88472.0),
        ("total",                      2009, 130377.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO contractual_obligations (obligation_type, year, amount)
               VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_base_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for contractual obligation problem")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    main(args.output)
