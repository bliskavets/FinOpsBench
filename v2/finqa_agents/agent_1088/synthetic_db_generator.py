import argparse
import sqlite3
import os

# Data derived from the scenario’s table.  "total" row is omitted – it can be recomputed.
DATA = [
    ("entergy arkansas", 4999),
    ("entergy gulf states louisiana", 3574),
    ("entergy louisiana", 5854),
    ("entergy mississippi", 3224),
    ("entergy new orleans", 745),
    ("entergy texas", 2543),
    ("system energy", 1139),
]

def build_database(db_path: str):
    # Remove old db if exists for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the main table that stores dependable generation capability
    cur.execute(
        """
        CREATE TABLE generation_capability (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            total_capacity_mw INTEGER NOT NULL
        );
        """
    )

    # Populate the table
    cur.executemany(
        "INSERT INTO generation_capability (company, total_capacity_mw) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Entenergy scenario")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created"
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
