import argparse
import sqlite3
import os


def create_db(path: str):
    """Create a SQLite database with the maturities data required to answer the question."""

    # Remove existing DB if any to guarantee idempotence
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # A minimal schema sufficient for the task
    cur.execute(
        """
        CREATE TABLE maturities (
            year TEXT PRIMARY KEY,
            amount INTEGER -- stored in thousands USD, without commas or dollar signs
        );
        """
    )

    # Data extracted from the scenario's table (amounts already cleaned)
    rows = [
        ("2007", 130206),
        ("2008", 33117),
        ("2009", 372725),
        ("2010", 265915),
        ("2011", 273761),
        ("thereafter", 1261265),
        ("total maturities", 2336989),
    ]

    cur.executemany("INSERT INTO maturities(year, amount) VALUES (?, ?);", rows)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
