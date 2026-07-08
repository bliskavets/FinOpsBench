import argparse
import sqlite3
from pathlib import Path


def create_benefit_payments_table(conn: sqlite3.Connection):
    """Create the table that will store anticipated benefit payments."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS benefit_payments (
            year TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_benefit_payments(conn: sqlite3.Connection):
    """Insert the rows that are essential for answering the question."""
    data = [
        ("2011", 7.2),
        ("2012", 8.2),
        ("2013", 8.6),
        ("2014", 9.5),
        ("2015", 10.0),
        ("2016-2020", 62.8),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO benefit_payments(year, amount_millions) VALUES(?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)

    try:
        create_benefit_payments_table(conn)
        populate_benefit_payments(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
