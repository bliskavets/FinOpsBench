import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a very small SQLite database that stores the 2017 effective tax rate
figures that are required to answer the question:
    "What is the difference between U.S. GAAP and adjusted effective income tax rate 2014 non-GAAP in 2017?"
Only the minimal data necessary for the computation are inserted at this stage
(the augmented version introduced later will expand this schema and dataset).
"""

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS tax_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        metric TEXT NOT NULL,   -- e.g., 'u.s. gaap', 'adjusted effective income tax rate 2014 non-gaap'
        year  INTEGER NOT NULL, -- e.g., 2017
        rate  REAL NOT NULL    -- numeric percentage value, e.g., 40.1 for 40.1%
    );
    """
]

# Minimal dataset required to solve the task.
DATA_ROWS = [
    ("u.s. gaap",                                           2017, 40.1),
    ("adjusted effective income tax rate 2014 non-gaap",    2017, 30.8),
]


def build_database(db_path: Path):
    """Builds the SQLite database at db_path, creating the necessary schema and
    inserting the minimal rows needed for the question.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        # Apply schema
        for stmt in SCHEMA_STATEMENTS:
            cur.execute(stmt)

        # Clear potential previous contents to make the script idempotent
        cur.execute("DELETE FROM tax_rates;")

        # Insert data
        cur.executemany(
            "INSERT INTO tax_rates (metric, year, rate) VALUES (?, ?, ?);",
            DATA_ROWS,
        )

        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the finance scenario.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored."
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
