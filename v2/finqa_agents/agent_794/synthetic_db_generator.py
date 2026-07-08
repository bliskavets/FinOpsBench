import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script creates a very small SQLite database that captures the figures
needed to determine the percentage change in the balance of the allowance for
 doubtful accounts receivable during 2015 for Advance Auto Parts, Inc.

The database deliberately contains *only* the information required for the
initial (non-augmented) environment.
"""

DATA_ROWS = [
    # period,                begin_balance, charges_expenses, deductions, end_balance (all in thousands)
    ("january 3 2015",       13295,          17182,            -14325,      16152),
    ("january 2 2016",       16152,          22067,            -12461,      25758),
    ("december 31 2016",     25758,          24597,            -21191,      29164),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS allowance_accounts;")
    cur.execute(
        """
        CREATE TABLE allowance_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period TEXT NOT NULL,
            begin_balance INTEGER NOT NULL,
            charges_expenses INTEGER NOT NULL,
            deductions INTEGER NOT NULL,
            end_balance INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO allowance_accounts (
            period,
            begin_balance,
            charges_expenses,
            deductions,
            end_balance
        ) VALUES (?,?,?,?,?);
        """,
        DATA_ROWS,
    )
    conn.commit()


def main(db_path: str):
    # Remove existing file to ensure a clean state
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the SQLite DB to create.")
    args = parser.parse_args()
    main(args.output)
