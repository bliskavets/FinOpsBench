import argparse
import sqlite3
import os

# Data for synthetic database based on the scenario
INTEREST_EXPENSE_DATA = [
    (2005, 116.4),
    (2006, 134.4),
    (2007, 149.4),
]

def create_db(path: str):
    # Delete existing db if it exists to ensure idempotency of the generator
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create a simple table that holds yearly interest expense values
    cur.execute(
        """
        CREATE TABLE interest_expense (
            year INTEGER PRIMARY KEY,
            expense REAL NOT NULL
        );
        """
    )

    # Populate the table with predefined values
    cur.executemany(
        "INSERT INTO interest_expense (year, expense) VALUES (?, ?);",
        INTEREST_EXPENSE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
