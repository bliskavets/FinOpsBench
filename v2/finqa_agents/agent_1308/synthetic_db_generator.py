import argparse
import os
import sqlite3


def generate_synthetic_db(db_path: str):
    """Create a minimal SQLite database containing the information
    necessary to compute the percentage change in working capital
    between 2011 and 2012.
    """
    # Remove existing database (if any) to guarantee a clean build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema that is sufficient for the task
    cur.execute(
        """
        CREATE TABLE balance_sheet (
            year INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, item)
        )
        """
    )

    # Insert the two required records for working capital
    data = [
        (2011, "working capital", 946.9),
        (2012, "working capital", 1079.8),
    ]
    cur.executemany(
        "INSERT INTO balance_sheet (year, item, amount) VALUES (?, ?, ?)", data
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be created.",
    )
    args = parser.parse_args()

    generate_synthetic_db(args.output)
