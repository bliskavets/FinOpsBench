import argparse
import sqlite3
import os


def create_db(db_path: str):
    # Remove existing db to ensure a clean build each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table capturing U.S. pharmaceutical sales return, rebate, and discount liability balances
    cur.execute(
        """
        CREATE TABLE us_pharma_liability (
            year INTEGER PRIMARY KEY,
            liability_end_of_year REAL -- stored in millions of dollars
        );
        """
    )

    # Data extracted from the scenario (dollars in millions)
    data = [
        (2017, 4172.0),  # End-of-year liability for 2017
        (2018, 4678.2),  # End-of-year liability for 2018
    ]

    cur.executemany("INSERT INTO us_pharma_liability (year, liability_end_of_year) VALUES (?, ?);", data)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for U.S. pharma liability question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    create_db(args.output)
