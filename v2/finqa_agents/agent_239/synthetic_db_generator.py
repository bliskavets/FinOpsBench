import argparse
import sqlite3
import os


def create_financials_table(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            value_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_financials(conn):
    """Insert the minimum set of rows required to answer the question.
    The numbers reflect the scenario text. Values are expressed in millions.
    """
    data = [
        ("cash from operations", 2018, 2357),
        ("cash from operations", 2017, 2227),
        ("cash from operations", 2016, 1619),
        ("non cash items", 2018, 287),
        ("non cash items", 2017, 1397),
        ("non cash items", 2016, 514),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO financials (metric, year, value_millions) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def generate_db(path: str):
    # Remove existing db to ensure idempotency
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        create_financials_table(conn)
        populate_financials(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to save the generated sqlite database.",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Synthetic finance database created at {args.output}")