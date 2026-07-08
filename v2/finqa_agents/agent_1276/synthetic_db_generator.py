import argparse
import sqlite3
import os

"""
This script generates a **minimal** synthetic SQLite database that contains exactly the
information required to answer the question:

    "What is the $500.0 million in principal paid in 2015 as a percentage of the
    $2.5 billion in outstanding borrowings?"

The two monetary figures come from the same textual sentence, and for the sake of a
database-backed environment we model them in a single table named `loan_activity`.
Only the data needed for 2015 is inserted at this stage (extra noise / additional
rows will be added in the augmented generator in a later step).
"""

def create_connection(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop in case it already exists (re-run safety)
    cur.execute("DROP TABLE IF EXISTS loan_activity;")
    # year: INT
    # principal_paid_million: REAL  – principal repayments made during the year (in millions)
    # outstanding_borrowings_billion: REAL – outstanding borrowings at year-end (in billions)
    cur.execute(
        """
        CREATE TABLE loan_activity (
            year INTEGER PRIMARY KEY,
            principal_paid_million REAL NOT NULL,
            outstanding_borrowings_billion REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the 2015 figures needed for the calculation
    cur.execute(
        "INSERT INTO loan_activity (year, principal_paid_million, outstanding_borrowings_billion) VALUES (?,?,?);",
        (2015, 500.0, 2.5),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be saved",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
