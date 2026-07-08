import argparse
import sqlite3
import os

def create_database(db_path: str):
    # Remove existing database if any to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a minimal table that is necessary to answer the question
    cur.execute(
        """
        CREATE TABLE interest_expense (
            year INTEGER PRIMARY KEY,
            amount_million INTEGER -- Amount expressed in millions of USD
        )
        """
    )

    # Populate with the figures mentioned in the scenario
    data = [
        (2010, 207),  # $207 million for 2010
        (2011, 298)   # $298 million for 2011
    ]
    cur.executemany("INSERT INTO interest_expense (year, amount_million) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored."
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
