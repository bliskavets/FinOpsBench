import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create an SQLite database containing only the pieces of information
    necessary to compute the requested ratio:
        1. Nuclear fuel expenses for 2017 (in millions)
        2. 2017 net revenue (in millions)
    """

    # Ensure the parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A minimalist schema that still leaves room for future extensions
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

    # Clear any existing rows (helpful if generator is re-run)
    cur.execute("DELETE FROM financial_metrics;")

    # Insert only the values required for the calculation
    rows = [
        # Net revenue for 2017
        (2017, "net revenue", 1469.0),
        # Nuclear fuel expenses contributing to 2017 results
        (2017, "nuclear fuel expenses", 108.0),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, amount_millions) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_database(args.output)
