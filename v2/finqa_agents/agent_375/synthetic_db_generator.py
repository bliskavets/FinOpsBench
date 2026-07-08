import sqlite3
import argparse
import os


def create_database(db_path: str):
    # Remove existing DB to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table that stores other income values for the utility by year
    cur.execute(
        """
        CREATE TABLE utility_other_income (
            year INTEGER PRIMARY KEY,
            other_income_million REAL
        );
        """
    )

    # Insert the two years we need for the computation
    data = [
        (2005, 111.0),  # $111 million in 2005
        (2006, 156.0)   # $156 million in 2006
    ]
    cur.executemany("INSERT INTO utility_other_income (year, other_income_million) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_database(args.output)
