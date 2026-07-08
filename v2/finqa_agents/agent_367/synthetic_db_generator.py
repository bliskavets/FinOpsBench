import argparse
import os
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a minimal SQLite database with the figures needed to answer the task.

    The schema is intentionally simple at this stage – just one table holding the
    basic net income available for common shares by year.
    """
    # Ensure the directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    # Remove pre-existing file to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE basic_net_income (
            year INTEGER PRIMARY KEY,
            amount INTEGER -- stored in thousands of USD as in the source table
        );
        """
    )

    # Populate with the required years
    data = [
        (2000, 212_958),
        (2001, 229_967),
        (2002, 161_272),
    ]
    cur.executemany("INSERT INTO basic_net_income (year, amount) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
