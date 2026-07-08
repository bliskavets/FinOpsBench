import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal synthetic SQLite database that captures the information
necessary to answer the question:

"Does a .5% decrease in discount rate have a greater impact on pension expense than a
 .5% decrease in expected long-term return on assets?"

The table `pension_expense_impacts` stores different assumption changes and the
associated estimated increase to 2008 pension expense (in millions of dollars).
Only the data relevant to this particular task are inserted so that tools built on
 top of this schema can fetch them.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to make reruns idempotent
    cur.execute("DROP TABLE IF EXISTS pension_expense_impacts")

    # Create schema
    cur.execute(
        """
        CREATE TABLE pension_expense_impacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assumption TEXT NOT NULL,
            impact_millions REAL NOT NULL
        )
        """
    )

    # Populate with the values extracted from the scenario
    rows = [
        (".5% decrease in discount rate", 1.0),
        (".5% decrease in expected long-term return on assets", 10.0),
        (".5% increase in compensation rate", 2.0),
    ]
    cur.executemany(
        "INSERT INTO pension_expense_impacts (assumption, impact_millions) VALUES (?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the pension-expense scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to create the SQLite database at")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directories exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()