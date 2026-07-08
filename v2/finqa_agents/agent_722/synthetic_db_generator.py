import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create an SQLite database populated with the minimal information
    required to answer the question about the percentage change in the balance
    of gross liability for unrecognized tax benefits between 2015 and 2016.
    """

    # Remove existing DB to ensure idempotency when the generator is re-run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Core table with the balances at end of year (in millions)
    cur.execute(
        """
        CREATE TABLE gross_unrecognized_tax_benefits (
            year INTEGER PRIMARY KEY,
            balance_end_year_millions REAL NOT NULL
        );
        """
    )

    # Insert the three years available from the source scenario
    data = [
        (2015, 74.6),
        (2016, 75.9),
        (2017, 61.5),
    ]
    cur.executemany(
        "INSERT INTO gross_unrecognized_tax_benefits (year, balance_end_year_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
