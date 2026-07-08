import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the synthetic sqlite database and populate it with the minimal
    data necessary to answer the question.

    Schema
    ------
    pretax_pension_expense
        year INTEGER PRIMARY KEY
        amount_million INTEGER  -- positive integer, amount in millions
    """

    # Remove the file if it already exists to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE pretax_pension_expense (
            year INTEGER PRIMARY KEY,
            amount_million INTEGER NOT NULL
        );
        """
    )

    # Populate with the values extracted from the scenario
    # 2009 : 117 million
    # 2010 : 41  million
    cur.executemany(
        "INSERT INTO pretax_pension_expense (year, amount_million) VALUES (?, ?);",
        [
            (2009, 117),
            (2010, 41),
        ],
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance database with minimal data required to answer the question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)