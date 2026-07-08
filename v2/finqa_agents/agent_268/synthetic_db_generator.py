import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: str):
    """Create a minimal SQLite database containing financial data for the
    Investment Management segment that is sufficient to answer the
    percentage-of-revenues question.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table to hold metric values (in millions of USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_management_financials (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (segment, year, metric)
        );
        """
    )

    # Insert the two metrics for 2012 that are required for the calculation
    rows = [
        ("Investment Management", 2012, "transaction_revenues", 416),
        ("Investment Management", 2012, "total_net_revenues", 5222),
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO investment_management_financials
            (segment, year, metric, amount_millions) VALUES (?, ?, ?, ?);""",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
