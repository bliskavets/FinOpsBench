import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script builds a small SQLite database that captures the data needed to
answer the question:
    "What is the percentage change in the number of non-vested performance
     awards from 2012 to 2013?"

Schema (minimal version)
========================
Table: performance_awards_yearly
    year INTEGER PRIMARY KEY
    non_vested_awards_thousand INTEGER    -- number of non-vested awards (in thousands)

Only the rows that are strictly necessary for the calculation are inserted,
PLUS one extra year to make the data look a bit more realistic.  Additional
noise will be added in the augmented generator later on.
"""

def create_db(path: Path):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Start fresh if the table already exists
    cur.execute("DROP TABLE IF EXISTS performance_awards_yearly")

    # Create the main table
    cur.execute(
        """
        CREATE TABLE performance_awards_yearly (
            year INTEGER PRIMARY KEY,
            non_vested_awards_thousand INTEGER
        )
        """
    )

    # Insert synthetic rows (values are taken from the narrative)
    data = [
        (2011, 350),    # arbitrary distractor value
        (2012, 509),    # beginning of 2013 => end of 2012
        (2013, 381),    # end of 2013
    ]

    cur.executemany(
        "INSERT INTO performance_awards_yearly (year, non_vested_awards_thousand) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent:
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
