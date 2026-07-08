import argparse
import sqlite3
import os


def create_synthetic_finance_db(path: str):
    """Create a synthetic SQLite database that stores the payables / receivables
    data needed to answer the question.  Only the fields required for the task
    are modelled to keep the environment self-contained but non-trivial.

    Schema:
        money_pool_balances
            year                INTEGER PRIMARY KEY
            amount_thousands    INTEGER      -- negative for payables, positive for receivables
    """
    # Remove existing DB if present to guarantee idempotency when re-running.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the required table.
    cur.execute(
        """
        CREATE TABLE money_pool_balances (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER
        );
        """
    )

    # Populate with the figures taken from the narrative table (in thousands).
    # Negative numbers represent payables (owed to the money pool).
    sample_rows = [
        (2017, -166_137),
        (2016, -51_232),
        (2015, -52_742),
        (2014,   2_218),  # positive => receivable
    ]

    cur.executemany(
        "INSERT INTO money_pool_balances (year, amount_thousands) VALUES (?, ?);",
        sample_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)


if __name__ == "__main__":
    main()
