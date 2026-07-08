import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: str):
    """Create a minimal SQLite database containing the information
    required to calculate the percent change in net revenue between 2016 and 2017.
    """
    Path(db_path).unlink(missing_ok=True)  # start from a clean file
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table for financial metrics
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert the specific data points needed for the task
    data = [
        (2016, "net_revenue", 644.2),
        (2017, "net_revenue", 626.8),
    ]
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database with minimal financial data."
    )
    parser.add_argument(
        "--output", type=str, default="synthetic_finance.db", help="Output DB file path"
    )
    args = parser.parse_args()
    create_db(args.output)
