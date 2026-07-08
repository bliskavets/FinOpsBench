import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create minimal schema needed for the question.

    The question asks about the percentage increase in *total compensation
    expense under the stock plan* from 2015 to 2016.  A single table that
    records, per fiscal year, the total compensation expense (in millions of
    dollars) is sufficient for the initial, non-augmented environment.
    """
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_compensation_expense (
            year INTEGER PRIMARY KEY,
            total_expense_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the specific figures referenced in the scenario.

    Data source (from scenario):
        • 2015 – $6.9 million
        • 2016 – $12.2 million
        • 2017 – $10.8 million
    """
    cursor = conn.cursor()

    # Clear the table first in case we re-run the generator.
    cursor.execute("DELETE FROM stock_compensation_expense;")

    seed_rows = [
        (2015, 6.9),
        (2016, 12.2),
        (2017, 10.8),
    ]
    cursor.executemany(
        "INSERT INTO stock_compensation_expense (year, total_expense_millions) VALUES (?, ?);",
        seed_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for compensation-expense scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh each time for reproducibility.

    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
