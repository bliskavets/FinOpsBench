import argparse
import sqlite3
import os

# Data extracted from scenario (in millions)
DATA = [
    ("long-term debt", 104.3),
    ("operating leases", 134.3),
    ("purchase obligations", 24.6),
    ("long-term income taxes payable", 137.0),
    ("other long-term liabilities", 191.4),
    ("total contractual obligations", 591.6),
]

def build_database(db_path: str):
    # If file exists, remove it so that script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a single table that stores obligation category and its total amount
    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL UNIQUE,
            total REAL NOT NULL
        );
        """
    )

    # Insert synthetic rows
    cur.executemany(
        "INSERT INTO contractual_obligations (category, total) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
