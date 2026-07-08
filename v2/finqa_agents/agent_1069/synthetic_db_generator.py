import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that stores yearly depreciation expenses (whole-company aggregate)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS depreciation_expenses (
            year INTEGER PRIMARY KEY,
            expense INTEGER   -- amount in millions of USD, positive integer
        );
        """
    )

    # (Optional future complexity) A lookup table of expense types – not strictly
    # required for the initial scenario but useful for extensibility.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE
        );
        """
    )

    # Bridge table should the data be split by category; kept empty for now.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS depreciation_by_category (
            year INTEGER,
            category_id INTEGER,
            amount INTEGER,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (year) REFERENCES depreciation_expenses(year),
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the minimal rows required to answer the question.

    We store the depreciation expenses for 2013-2015 exactly as they appear in
    the scenario description.
    """

    data = [
        (2013, 374),
        (2014, 392),
        (2015, 405),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO depreciation_expenses(year, expense) VALUES (?, ?);",
        data,
    )
    conn.commit()


def build_database(path: Path):
    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    # Remove any existing db to start fresh
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
