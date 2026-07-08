import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB generator (initial version)

The database only contains the information strictly needed to compute the
answer to the question:
    "How much of the oil production is estimated to be produced from unproved
     reserves at Dec 31, 2004, in mmbbls?"

Schema
------
1. production_estimates
       area TEXT PRIMARY KEY,
       volume_mmbbl REAL             -- forecast oil production volume for 2005

2. reserve_percentages
       reserve_type TEXT PRIMARY KEY,  -- e.g. "proved"
       percentage REAL,                -- expressed as 0–100
       as_of_date TEXT                 -- we keep the date so that future
                                         augmentations can have multiple
                                         snapshots

Only the rows that are necessary for the computation are inserted.
"""

PRODUCTION_ROWS = [
    ("united states onshore", 12.0),
    ("united states offshore", 10.0),
    ("canada", 12.0),
    ("international", 26.0),
]

RESERVE_PERCENTAGE_ROWS = [
    ("proved", 95.0, "2004-12-31"),
]


def create_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Drop tables if they already exist (allows regeneration)
    cur.execute("DROP TABLE IF EXISTS production_estimates;")
    cur.execute("DROP TABLE IF EXISTS reserve_percentages;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE production_estimates (
            area TEXT PRIMARY KEY,
            volume_mmbbl REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reserve_percentages (
            reserve_type TEXT PRIMARY KEY,
            percentage REAL NOT NULL,
            as_of_date TEXT NOT NULL
        );
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO production_estimates(area, volume_mmbbl) VALUES (?, ?);",
        PRODUCTION_ROWS,
    )

    cur.executemany(
        "INSERT INTO reserve_percentages(reserve_type, percentage, as_of_date) VALUES (?, ?, ?);",
        RESERVE_PERCENTAGE_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database file.")
    args = parser.parse_args()

    create_db(Path(args.output))
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
