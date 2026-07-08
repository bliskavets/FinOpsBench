import argparse
import os
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create a SQLite database containing the minimal schema needed for the task.

    The task only requires knowledge of R&D expenses for the fiscal years 2015–2017.
    We therefore create a single table `research_development_expense` with
    a row per year and the value expressed in millions of USD.
    """

    # Remove any existing file so that the script is idempotent.
    if Path(db_path).exists():
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE research_development_expense (
            year INTEGER PRIMARY KEY,
            expense_million REAL NOT NULL
        );
        """
    )

    # Populate with the values found in the scenario description
    expenses = [
        (2015, 119.0),  # USD millions
        (2016, 78.0),
        (2017, 72.0),
    ]
    cur.executemany(
        "INSERT INTO research_development_expense (year, expense_million) VALUES (?, ?);",
        expenses,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
