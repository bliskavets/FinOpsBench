import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a sqlite database containing the minimum schema required to
    compute the percentage change in goodwill balance between 2015 and 2016.
    """
    # Remove existing database if it exists so that the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # This table stores the goodwill balance *at end of year* for each fiscal year.
    cur.execute(
        """
        CREATE TABLE goodwill_balances (
            year INTEGER PRIMARY KEY,
            balance_at_end INTEGER  -- stored in whole dollars
        );
        """
    )

    # Insert the relevant rows for the years 2015 and 2016. Values are taken
    # directly from the scenario table (commas removed).
    data = [
        (2015, 1636526),
        (2016, 1679116),
        # An additional row is inserted for 2014 to make the table look more realistic,
        # though it is not strictly needed to answer the target question.
        (2014, 1642438),
    ]
    cur.executemany("INSERT INTO goodwill_balances (year, balance_at_end) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for goodwill question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
