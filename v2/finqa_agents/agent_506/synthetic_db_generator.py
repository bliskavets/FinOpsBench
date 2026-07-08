import argparse
import sqlite3
import os

DEFAULT_DB_NAME = "synthetic_finance.db"

def create_connection(db_file: str):
    """ create a database connection to a SQLite database """
    conn = sqlite3.connect(db_file)
    return conn

def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop tables if they already exist for idempotency
    cur.execute("DROP TABLE IF EXISTS impact_effective_tax_rate")
    cur.execute("DROP TABLE IF EXISTS unrecognized_tax_benefits_balance")

    # Table that keeps how much of the unrecognized tax benefits would
    # impact the effective tax rate if recognised
    cur.execute(
        """
        CREATE TABLE impact_effective_tax_rate (
            year INTEGER PRIMARY KEY,
            impact_million REAL NOT NULL
        )
        """
    )

    # Table that stores the closing balance of unrecognized tax benefits
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits_balance (
            year INTEGER PRIMARY KEY,
            balance_million REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert rows for several years to make the DB look more realistic
    impact_rows = [
        (2008, 80.0),
        (2009, 75.0),
        (2010, 85.0),  # value needed for the answer
        (2011, 82.0)
    ]

    balance_rows = [
        (2008, 110.0),
        (2009, 77.0),
        (2010, 100.0),  # value needed for the answer
        (2011, 105.0)
    ]

    cur.executemany(
        "INSERT INTO impact_effective_tax_rate(year, impact_million) VALUES(?, ?)",
        impact_rows
    )

    cur.executemany(
        "INSERT INTO unrecognized_tax_benefits_balance(year, balance_million) VALUES(?, ?)",
        balance_rows
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default=DEFAULT_DB_NAME, help='Path where the sqlite DB will be saved')
    args = parser.parse_args()

    # Remove existing file if present for a clean build
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_db(conn)
        populate_db(conn)
    finally:
        conn.close()


if __name__ == '__main__':
    main()