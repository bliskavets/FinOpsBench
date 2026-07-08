import argparse
import sqlite3
import os

"""
This script builds a very small SQLite database that is JUST enough to
answer the question:
    "What is the percent change in information technology integration from 2006 to 2007?"

Schema (minimal version):
---------------------------------------------------
expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    year INTEGER NOT NULL,
    amount_millions REAL NOT NULL            -- values are expressed in millions
)
---------------------------------------------------
Only the three rows corresponding to the category
"information technology integration" for the years 2006-2008 are inserted.
Additional rows / tables meant to act as distractors will be added in the
augmented version; for the initial version we stick to the bare minimum.
"""

def build_db(db_path: str):
    # Remove existing db if present so that the script is idempotent when re-run.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )

    # Insert only the required rows for now.
    expense_rows = [
        ("information technology integration", 2006, 3.0),
        ("information technology integration", 2007, 2.6),
        ("information technology integration", 2008, 0.9),
    ]

    cur.executemany(
        "INSERT INTO expenses (category, year, amount_millions) VALUES (?, ?, ?);",
        expense_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()