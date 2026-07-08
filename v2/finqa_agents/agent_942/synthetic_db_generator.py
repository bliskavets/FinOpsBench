import argparse
import sqlite3
import os


def create_database(db_path: str):
    # Remove existing database if any for a clean build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table stores annual R&D expense in millions of USD
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS research_development_expense (
            year INTEGER PRIMARY KEY,
            amount_million REAL
        );
        """
    )

    # Populate with the values mentioned in the scenario text
    expenses = [
        (2015, 119.0),
        (2016, 78.0),
        (2017, 72.0),
    ]
    cur.executemany(
        "INSERT INTO research_development_expense (year, amount_million) VALUES (?, ?);",
        expenses,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for R&D expense question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    create_database(args.output)
