import argparse
import sqlite3
import os


def create_db(db_path: str):
    # If database already exists, remove it to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple schema that is sufficient to answer the question
    # We keep it intentionally minimal for the initial (non-augmented) version
    cur.execute(
        """
        CREATE TABLE operating_income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            income_millions REAL NOT NULL
        );
        """
    )

    # Insert the data points required for the question
    data = [
        ("Technical Solutions", 2017, 21.0),
        ("Technical Solutions", 2018, 32.0),
    ]

    cur.executemany(
        "INSERT INTO operating_income (segment, fiscal_year, income_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
