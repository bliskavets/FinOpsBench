import argparse
import sqlite3
import os

def create_database(db_path: str):
    # Remove existing db if present for idempotency during regeneration
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Basic financial table capturing yearly cash-flow items
    cur.execute(
        """
        CREATE TABLE financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Populate only the rows that are strictly necessary to answer the question.
    # Additional rows will be added later in the augmented version.
    data = [
        ("cash provided by operating activities", 2006, 2880.0),
        ("cash provided by operating activities", 2007, 3277.0),
        ("cash provided by operating activities", 2008, 4070.0),
    ]

    cur.executemany(
        "INSERT INTO financials (category, year, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created"
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()