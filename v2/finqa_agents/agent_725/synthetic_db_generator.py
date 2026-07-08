import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a SQLite database with minimal data required for the task."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table for yearly financial metrics
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert necessary data: cash flow for 2011-2013 (values are in millions)
    data = [
        (2011, "cash_flow", 1001),
        (2012, "cash_flow", 1225),
        (2013, "cash_flow", 1170),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, amount_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()

    # Remove existing db if present to ensure idempotency
    if db_path.exists():
        db_path.unlink()

    create_database(db_path)


if __name__ == "__main__":
    main()
