import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Creates and populates a synthetic finance SQLite database sufficient to
    answer questions about cash, cash equivalents & short-term investments.
    """
    # Remove existing DB to start fresh so running the generator twice is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: one table storing year-specific values for various metrics
    cur.execute(
        """
        CREATE TABLE financials (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the data that matters for the task.  All amounts are already
    # expressed in millions of USD to keep things simple.
    data = [
        (2006, "cash_cash_equivalents_and_short_term_investments", 10110),
        (2007, "cash_cash_equivalents_and_short_term_investments", 15386),
        (2008, "cash_cash_equivalents_and_short_term_investments", 24490),
    ]

    cur.executemany(
        "INSERT INTO financials (year, metric, value_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to save the generated SQLite database",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
