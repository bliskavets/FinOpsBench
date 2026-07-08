import argparse
import sqlite3
import os

"""
This script builds a **minimal** synthetic SQLite database that is sufficient to
answer the question:
    "for 2012 and 2013 , what was average foreign exchange income in millions?"

Schema chosen (very small on purpose for the initial environment):
------------------------------------------------------------------
1. trading_revenue
   - id                INTEGER PRIMARY KEY
   - year              INTEGER  -- calendar year (e.g., 2013)
   - category          TEXT     -- revenue category (e.g., 'foreign exchange')
   - amount_million    REAL     -- income in millions of USD

Only the rows necessary for the task are inserted.  Other categories are
ignored for the initial/simple environment; they will be added later in the
augmented version.
"""

def build_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Connect (will create if not exists) and build schema
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to allow repeatable runs
    cur.execute("DROP TABLE IF EXISTS trading_revenue")

    # Create table
    cur.execute(
        """
        CREATE TABLE trading_revenue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million REAL NOT NULL
        )
        """
    )

    # Insert the two rows relevant to the question
    rows = [
        (2013, "foreign exchange", 94.0),
        (2012, "foreign exchange", 92.0),
    ]
    cur.executemany(
        "INSERT INTO trading_revenue (year, category, amount_million) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
