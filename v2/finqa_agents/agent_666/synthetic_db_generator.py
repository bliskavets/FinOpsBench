import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal SQLite database that is sufficient to answer the
question: "What was the estimated percentual increase in the expected
volatility observed during 2007 and 2008?"

Schema (initial version)
-----------------------
option_assumptions
    year                INTEGER PRIMARY KEY
    expected_volatility REAL      -- expressed as a decimal (e.g. 0.3845 for 38.45%)

Only the data that is required for solving the task is inserted, but nothing
prevents additional data from being added later during augmentation.
"""

def build_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing database to allow clean regeneration
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE option_assumptions (
            year                INTEGER PRIMARY KEY,
            expected_volatility REAL NOT NULL
        )
        """
    )

    # Populate with the figures extracted from the scenario
    data = [
        (2006, 0.3534),
        (2007, 0.3677),
        (2008, 0.3845),
    ]
    cur.executemany("INSERT INTO option_assumptions (year, expected_volatility) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for expected volatility question")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path of the SQLite DB to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
