import argparse
import sqlite3
from datetime import datetime


def create_db(path: str):
    """Creates a synthetic SQLite database containing Schlumberger's year-end share balances
    needed to answer the question.
    
    Table: share_balances
        date TEXT    -- ISO formatted date (YYYY-MM-DD)
        shares_outstanding REAL -- Shares outstanding in millions
    """
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_balances (
            date TEXT PRIMARY KEY,
            shares_outstanding REAL NOT NULL
        );
        """
    )

    # 2. Populate only the rows that are strictly necessary for the task.
    data = [
        ("2008-12-31", 1194),  # Ending balance 2008 (beginning of 2009)
        ("2009-12-31", 1195),  # Ending balance 2009
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO share_balances (date, shares_outstanding) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
