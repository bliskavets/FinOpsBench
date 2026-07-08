import argparse
import sqlite3
from datetime import datetime

"""
This script generates a very small synthetic SQLite database that only contains the
information strictly needed to answer the question about Humana’s 2-Nov-2018
dividend declaration.

The schema is intentionally minimal at this stage – it will be augmented in a
later step of the task.

Table: Dividends
--------------------------------------------------------------
id                          INTEGER  PRIMARY KEY
company                     TEXT     – company name (here always "Humana")
declaration_date            TEXT     – ISO-formatted date string YYYY-MM-DD
per_share_amount_usd        REAL     – dividend per share in USD
aggregate_amount_millions   REAL     – total dividend amount in millions USD
--------------------------------------------------------------

We pre-populate the table with three years of quarterly dividend data so that
the correct row for 2-Nov-2018 exists whilst a couple of irrelevant rows are
also present (2016/2017) to prevent degenerate single-row lookup solutions.
"""

def create_schema(conn: sqlite3.Connection):
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS Dividends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            declaration_date TEXT NOT NULL,
            per_share_amount_usd REAL NOT NULL,
            aggregate_amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cursor = conn.cursor()

    data = [
        # Some other historical dividend rows (noise)
        ("Humana", "2016-11-02", 0.29, 40),
        ("Humana", "2017-11-03", 0.40, 58),
        # The row that is relevant to the question
        ("Humana", "2018-11-02", 0.50, 68),
    ]

    cursor.executemany(
        """
        INSERT INTO Dividends (
            company, declaration_date, per_share_amount_usd, aggregate_amount_millions
        ) VALUES (?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be created.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()