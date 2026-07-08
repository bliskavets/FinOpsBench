import argparse
import sqlite3
import os


def create_tables(conn):
    cur = conn.cursor()
    # Table storing various financial metrics per year. For now, only what is needed for the task is populated.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn):
    cur = conn.cursor()
    # Insert the two rows required to compute growth of total intangibles 2014 net between 2007 and 2008
    data = [
        (2007, "total_intangibles_2014_net", 2455.4),
        (2008, "total_intangibles_2014_net", 4054.1),
    ]
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, value) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database to create")
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()