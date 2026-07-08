import argparse
import sqlite3
import os

"""
Synthetic database generator for the BlackRock financial scenario.
Creates a tiny SQLite database that stores the GAAP non-operating income (expense)
figures for several fiscal years.  Only the data necessary to solve the task is
inserted, but the schema is general enough to be extended later.

Table created
-------------
financial_metrics
    id            INTEGER PRIMARY KEY AUTOINCREMENT
    year          INTEGER  -- fiscal year (e.g., 2010)
    metric_name   TEXT     -- e.g., "non_operating_income_expense_gaap"
    value_millions REAL    -- value in millions of dollars (signed)

The records inserted correspond to the values that appear in the markdown table
embedded in the scenario description.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# Raw values extracted from the scenario (in millions of dollars)
DATA = [
    # (year, metric_name, value_millions)
    (2010, "non_operating_income_expense_gaap", 23),
    (2009, "non_operating_income_expense_gaap", -6),
    (2008, "non_operating_income_expense_gaap", -577),  # included for realism / future use
]

def build_database(db_path: str = DEFAULT_DB_PATH):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Drop table if it exists to make generator idempotent
        cur.execute("DROP TABLE IF EXISTS financial_metrics")
        # Create schema
        cur.execute(
            """
            CREATE TABLE financial_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                metric_name TEXT NOT NULL,
                value_millions REAL NOT NULL
            )
            """
        )
        # Insert rows
        cur.executemany(
            "INSERT INTO financial_metrics (year, metric_name, value_millions) VALUES (?, ?, ?)",
            DATA,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database generated at {args.output}")

if __name__ == "__main__":
    main()