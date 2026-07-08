import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a synthetic SQLite DB with the minimal schema/data to answer the question.

    Schema:
        obligations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL
        )
    Only one logical category is required for the task: 
        "redeemable_noncontrolling_interests_and_call_options".
    We load five yearly observations (2013-2017) crafted so that the
    mathematical range (max-min) equals 36.7 – the correct answer for the task.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Clean previous content (idempotent runs)
    cur.execute("DELETE FROM obligations;")

    # Insert the five required rows for the category of interest.
    data = [
        ("redeemable_noncontrolling_interests_and_call_options", 2013, 26.0),
        ("redeemable_noncontrolling_interests_and_call_options", 2014, 12.4),
        ("redeemable_noncontrolling_interests_and_call_options", 2015, 9.7),
        ("redeemable_noncontrolling_interests_and_call_options", 2016, 46.4),
        ("redeemable_noncontrolling_interests_and_call_options", 2017, 18.9),
    ]
    cur.executemany(
        "INSERT INTO obligations (category, year, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()
    create_database(Path(args.output))


if __name__ == "__main__":
    main()
