import sqlite3
import argparse
import os

# --------------------------------------------------
# Synthetic DB Generator for the finance scenario
# --------------------------------------------------
# This script generates a minimal SQLite database that contains
# just enough information to compute the percent increase of
# interest expense allocable to continuing operations between
# 2011 and 2012.
#
# The database schema is intentionally simple at this stage:
#   Table: interest_expense
#       year               INTEGER  -- calendar year
#       category           TEXT     -- e.g. 'continuing_operations', 'discontinued_operations'
#       amount_million     REAL     -- interest expense in millions of USD
#
# Only the rows required to answer the question are inserted, but the
# schema leaves room for extension in later steps (augmented version).
# --------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_expense (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the minimal rows needed for the scenario."""
    rows = [
        # Interest expense allocable to continuing operations
        (2011, "continuing_operations", 220.5),
        (2012, "continuing_operations", 245.2),
        # A few distractor rows (not necessary for the basic solution but useful later)
        (2011, "discontinued_operations", 47.4),
        (2012, "discontinued_operations", 3.1),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO interest_expense (year, category, amount_million) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the scenario.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create and populate the database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()

    print(f"Synthetic finance database created at {args.output}")


if __name__ == "__main__":
    main()
