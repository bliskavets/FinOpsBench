import argparse
import sqlite3
import os

def create_db(path: str):
    """Create a SQLite DB with pension expense data for 2018 and 2019."""
    # Remove existing file to recreate from scratch (helps when re-running the generator)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create a simple table that stores the pension expense (including special items) per fiscal year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pension_expenses (
            year INTEGER PRIMARY KEY,
            expense_including_special_items REAL NOT NULL
        );
        """
    )

    # Insert the two data rows extracted from the scenario
    # 2019 : $27.6  |  2018 : $91.8
    data = [
        (2018, 91.8),
        (2019, 27.6),
    ]
    cur.executemany(
        "INSERT INTO pension_expenses (year, expense_including_special_items) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for pension expenses question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()