import sqlite3
import argparse
import os

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database containing the information needed to
answer the question:
    "What is the net change in the balance of the other unrealized comprehensive income in 2001?"

Schema (minimal version):
    other_unrealized_comprehensive_income
        year        INTEGER PRIMARY KEY
        balance     INTEGER  -- dollar amount in millions, as presented in the disclosure

Only the two years relevant for computing the net change (2000 and 2001)
are inserted.
"""

def create_database(db_path: str):
    # Remove existing DB (helps when re-running the generator during testing)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the required table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS other_unrealized_comprehensive_income (
            year INTEGER PRIMARY KEY,
            balance INTEGER
        )
        """
    )

    # Insert only the rows strictly necessary for the computation
    data = [
        (2000, -1),   # $ -1 million
        (2001, 70)    # $ 70 million
    ]

    cur.executemany(
        "INSERT INTO other_unrealized_comprehensive_income (year, balance) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )

    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
