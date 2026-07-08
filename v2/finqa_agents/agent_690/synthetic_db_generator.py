import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the
# numerical facts required to answer the question:
#   "As of December 31, 2012, what was the year-to-date percent of the share
#    repurchase under the program for $4.2 billion?"
#
# The percentage can be computed from two pieces of information contained
# in the disclosure narrative:
#   1. Total shares repurchased under the programme – 54.3 million shares
#   2. Aggregate cash spent – USD 4.2 billion
#
# Instead of hard-coding the percentage, we store those two raw facts in a
# table called `repurchase_program_summary`.  Down-stream tooling will read
# the two values, perform the necessary arithmetic and format the answer.
# -----------------------------------------------------------------------------

def create_schema(cursor: sqlite3.Cursor):
    """Create the database schema needed for the task."""
    # A single-row table that captures the cumulative status of the programme
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_program_summary (
            id               INTEGER PRIMARY KEY,
            as_of_date       TEXT NOT NULL,        -- ISO-8601 date string, e.g. "2012-12-31"
            shares_millions  REAL  NOT NULL,       -- cumulative shares repurchased (in millions)
            cash_billions    REAL  NOT NULL        -- cumulative cash spent (in billions of USD)
        );
        """
    )


def seed_data(cursor: sqlite3.Cursor):
    """Insert the single factual record relevant to the question."""
    cursor.execute(
        """
        INSERT INTO repurchase_program_summary (id, as_of_date, shares_millions, cash_billions)
        VALUES (1, '2012-12-31', 54.3, 4.2)
        ON CONFLICT(id) DO NOTHING;  -- allow re-runs without duplication
        """
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure the directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        create_schema(cur)
        seed_data(cur)
        conn.commit()

    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
