import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a SQLite database that contains the minimal schema and data
    needed to answer the question about the change in the December 31 balance
    of the allowance for uncollectible accounts from 2017 to 2018.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS allowance_balances")

    # Table for balance of allowance for uncollectible accounts
    cur.execute(
        """
        CREATE TABLE allowance_balances (
            year INTEGER PRIMARY KEY,
            balance_dec31 REAL    -- signed amount recorded at year-end (in millions)
        );
        """
    )

    # Insert the synthetic data derived from the scenario
    data = [
        (2016, -40),   # balance as of Dec 31, 2016
        (2017, -42),   # balance as of Dec 31, 2017
        (2018, -45)    # balance as of Dec 31, 2018
    ]
    cur.executemany("INSERT INTO allowance_balances (year, balance_dec31) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
