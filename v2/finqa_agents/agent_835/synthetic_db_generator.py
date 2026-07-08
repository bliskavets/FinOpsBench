import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal synthetic SQLite database that mirrors the
information required to answer the question:
    "Considering the years 2016-2018, what is the average expense for the
     significant plans in the U.K.?"

The database contains a single table – defined_contribution_plan_expenses –
with one row per (region, year) pair and the corresponding expense figure.
Only the data really needed for the current task (plus a few additional rows
for other regions) are inserted at this stage.  A richer schema will be
constructed in the augmented version of the environment.
"""

def build_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so that re-running the script
    # produces a clean database each time.
    cur.execute("DROP TABLE IF EXISTS defined_contribution_plan_expenses")

    cur.execute(
        """
        CREATE TABLE defined_contribution_plan_expenses (
            region   TEXT NOT NULL,
            year     INTEGER NOT NULL,
            expense  REAL NOT NULL,
            PRIMARY KEY (region, year)
        )
        """
    )

    # Insert data for the U.K. along with some other regions from the scenario
    sample_rows = [
        # region, year, expense
        ("U.K.", 2016, 43.0),
        ("U.K.", 2017, 43.0),
        ("U.K.", 2018, 45.0),
        ("U.S.", 2016, 121.0),
        ("U.S.", 2017, 105.0),
        ("U.S.", 2018, 98.0),
        ("Netherlands & Canada", 2016, 27.0),
        ("Netherlands & Canada", 2017, 25.0),
        ("Netherlands & Canada", 2018, 25.0),
    ]

    cur.executemany(
        "INSERT INTO defined_contribution_plan_expenses (region, year, expense) VALUES (?, ?, ?)",
        sample_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
