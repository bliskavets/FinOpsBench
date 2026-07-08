import argparse
import sqlite3
from pathlib import Path


def create_connection(db_file: str):
    conn = sqlite3.connect(db_file)
    return conn


def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Only the minimal schema required to answer the question: yearly year‐end balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS year_end_balances (
            year INTEGER PRIMARY KEY,
            balance_dec_31 INTEGER -- stored in thousands of dollars as in source document
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Data derived from the scenario table (in thousands)
    data = [
        (2007, 756703),
        (2008, 846258),
        (2009, 938087),
        (2010, 1035204),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO year_end_balances(year, balance_dec_31) VALUES(?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file.")
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()