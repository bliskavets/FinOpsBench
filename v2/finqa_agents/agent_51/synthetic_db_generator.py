import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rent_expenses (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic data that mirror the disclosure in the scenario."""
    rows = [
        (2009, 14.1),
        (2010, 21.3),
        (2011, 26.7),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO rent_expenses(year, amount_millions) VALUES(?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the rent-expense scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Create and populate the database
    with sqlite3.connect(args.output) as conn:
        create_schema(conn)
        seed_data(conn)
    print(f"Synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
