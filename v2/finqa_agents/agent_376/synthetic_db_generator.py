import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create an SQLite database with a single table that contains the year-end
    commercial mortgage recourse obligation balances (in millions)."""
    conn = sqlite3.connect(db_path)

    with conn:
        # Drop the table if it exists – ensures idempotency when re-run
        conn.execute("DROP TABLE IF EXISTS commercial_mortgage_recourse_obligations")

        # Create the table
        conn.execute(
            """
            CREATE TABLE commercial_mortgage_recourse_obligations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                date_label TEXT NOT NULL,
                balance_millions REAL NOT NULL
            )
            """
        )

        # Insert the two relevant rows for 2014 and 2013 (December 31)
        data = [
            (2014, "December 31", 35.0),
            (2013, "December 31", 33.0),
        ]
        conn.executemany(
            "INSERT INTO commercial_mortgage_recourse_obligations (year, date_label, balance_millions) VALUES (?, ?, ?)",
            data,
        )

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()
