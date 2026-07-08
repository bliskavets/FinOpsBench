import argparse
import sqlite3
from pathlib import Path


def build_database(db_path: Path):
    """Create a minimal SQLite database with stock performance data
    needed to compute cumulative total shareholder return for the
    specific question (DISCB from 2008-09-18 to 2008-12-31).
    """

    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Drop the table if it already exists to make the script idempotent
    cursor.execute("DROP TABLE IF EXISTS stock_performance")

    # Create the table
    cursor.execute(
        """
        CREATE TABLE stock_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_symbol TEXT NOT NULL,
            price_date TEXT NOT NULL,   -- ISO date string YYYY-MM-DD
            cumulative_value REAL NOT NULL  -- Assumes base 100 on 2008-09-18
        )
        """
    )

    # Insert the data taken from the scenario's table
    rows = [
        ("DISCA", "2008-09-18", 100.00),
        ("DISCA", "2008-09-30", 103.19),
        ("DISCA", "2008-12-31", 102.53),
        ("DISCB", "2008-09-18", 100.00),
        ("DISCB", "2008-09-30", 105.54),
        ("DISCB", "2008-12-31", 78.53),
        ("DISCK", "2008-09-18", 100.00),
        ("DISCK", "2008-09-30", 88.50),
        ("DISCK", "2008-12-31", 83.69),
        ("S&P 500", "2008-09-18", 100.00),
        ("S&P 500", "2008-09-30", 96.54),
        ("S&P 500", "2008-12-31", 74.86),
        ("Peer Group", "2008-09-18", 100.00),
        ("Peer Group", "2008-09-30", 92.67),
        ("Peer Group", "2008-12-31", 68.79),
    ]

    cursor.executemany(
        "INSERT INTO stock_performance (stock_symbol, price_date, cumulative_value) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the stock performance scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    build_database(Path(args.output))
