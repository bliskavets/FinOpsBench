import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that stores year-end balances of the reconciliation schedule
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS utr_balances (
            year INTEGER PRIMARY KEY,
            balance_dec31_mil INTEGER
        );
        """
    )

    # Table that stores the liability disclosure appearing in the narrative
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS utr_liabilities (
            year INTEGER PRIMARY KEY,
            liability_mil INTEGER
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert balance at December 31 for each year (in millions)
    balances = [
        (2015, 218),
        (2014, 191),
        (2013, 141),  # not actually needed for the question, but keeps data realistic
    ]

    cur.executemany("INSERT OR REPLACE INTO utr_balances VALUES (?, ?);", balances)

    # Insert liability amounts disclosed in narrative (in millions)
    liabilities = [
        (2015, 180),
        (2014, 154),
        (2013, 141),
    ]
    cur.executemany("INSERT OR REPLACE INTO utr_liabilities VALUES (?, ?);", liabilities)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for uncertain tax positions example.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be saved.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
