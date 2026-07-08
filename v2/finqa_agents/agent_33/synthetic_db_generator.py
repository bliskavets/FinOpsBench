import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator for the corporate-expense scenario
# ---------------------------------------------------------------------------
# The database focuses on the items that are required to answer the question
# plus a handful of other rows that appear in the original excerpt so that
# the schema looks realistic.  Each row represents a single (item, year)
# observation with the monetary value expressed in millions of USD.
# ---------------------------------------------------------------------------

DEFAULT_DB_NAME = "synthetic_finance.db"

CORPORATE_EXPENSE_ROWS = [
    # item, year, value_in_millions
    ("general and administrative expense", 2016, -80.9),
    ("general and administrative expense", 2015, -70.1),
    ("defined benefit plan income", 2016, 2.9),
    ("defined benefit plan income", 2015, 6.1),
    ("defined benefit plan recognition of actuarial losses", 2016, -1.9),
    ("defined benefit plan recognition of actuarial losses", 2015, -2.5),
    ("norcraft transaction costs", 2016, 0.0),          # none reported
    ("norcraft transaction costs", 2015, -15.1),
    ("total corporate expenses", 2016, -79.9),
    ("total corporate expenses", 2015, -81.6),
]


def build_database(db_path: Path):
    # Remove existing database if present to have a clean build each run.
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: one table with a composite primary key.
    cur.execute(
        """
        CREATE TABLE corporate_expenses (
            item TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (item, year)
        );
        """
    )

    # Populate the table with the synthetic rows defined above.
    cur.executemany(
        "INSERT INTO corporate_expenses (item, year, value) VALUES (?, ?, ?);",
        CORPORATE_EXPENSE_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the corporate-expense scenario."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_NAME,
        help="Path of the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
