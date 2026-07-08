import argparse
import sqlite3
import os
from datetime import datetime

def create_db(path: str):
    # Remove existing DB if present to guarantee a fresh build
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Table that stores the balance of unrecognised tax benefits at different dates
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of DATE NOT NULL,
            balance INTEGER NOT NULL                -- stored in whole dollars
        );
        """
    )

    # 2. Table that stores projected changes coming from various events (e.g. IRS examinations)
    cur.execute(
        """
        CREATE TABLE projected_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            low_reduction INTEGER NOT NULL,   -- minimum expected decrease (positive number)
            high_reduction INTEGER NOT NULL   -- maximum expected decrease (positive number)
        );
        """
    )

    # Populate with the minimal data required for the problem statement
    balances = [
        ("2009-06-30", 62965),  # arbitrary background data – not used for the answer
        ("2010-06-30", 7187),
        ("2011-06-30", 8897),   # key figure for the task
    ]
    cur.executemany("INSERT INTO unrecognized_tax_benefits (as_of, balance) VALUES (?, ?);", balances)

    # Projected reduction range extracted from scenario (could reduce by $3 000 – $4 000)
    cur.execute(
        """
        INSERT INTO projected_changes (description, low_reduction, high_reduction)
        VALUES (
            'IRS examination & statute expirations potential impact within 12 months of 2011-06-30',
            3000,
            4000
        );
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
