import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Creates the minimal schema needed for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Inserts synthetic data sufficient to answer the task."""
    rows = [
        # Data we need for the question (amounts are in millions)
        (2007, "total_debt", 4920.0),
        (2007, "cash_cash_equivalents_and_marketable_securities", 2955.0),

        # A bit of extra, irrelevant data to look slightly more realistic.
        (2006, "total_debt", 3553.0),
        (2006, "cash_cash_equivalents_and_marketable_securities", 2084.0),
        (2005, "total_debt", 2381.0),
        (2005, "cash_cash_equivalents_and_marketable_securities", 1072.0),
    ]

    conn.executemany(
        """INSERT INTO financial_metrics (year, metric, amount) VALUES (?, ?, ?);""",
        rows,
    )
    conn.commit()


def generate_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh each time
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be written.")
    args = parser.parse_args()

    generate_db(Path(args.output))
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()