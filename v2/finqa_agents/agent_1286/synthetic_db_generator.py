import argparse
import sqlite3
import os


def create_database(path: str):
    """
    Creates a SQLite database with synthetic financial data necessary to
    answer the question:
        "What percentage of specialty businesses sales were due to chemicals sales in 2004?"

    Two tables are created:
        1. specialty_segment_sales  (year INTEGER PRIMARY KEY, sales_millions REAL)
        2. chemical_segment_sales   (year INTEGER PRIMARY KEY, sales_millions REAL)

    The values are taken from the narrative (but hard-coded here because we are
    building a synthetic DB).  Additional years are inserted so the DB does not
    look trivial.
    """
    # Remove existing DB to ensure idempotency in repeated runs
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE specialty_segment_sales (
            year INTEGER PRIMARY KEY,
            sales_millions REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE chemical_segment_sales (
            year INTEGER PRIMARY KEY,
            sales_millions REAL
        );
        """
    )

    # Insert synthetic data (values in millions of dollars)
    specialty_data = [
        (2003, 1235.0),
        (2004, 1120.0),
        (2005, 915.0),
    ]

    chemical_data = [
        (2003, 625.0),
        (2004, 672.0),
        (2005, 692.0),
    ]

    cur.executemany("INSERT INTO specialty_segment_sales VALUES (?, ?);", specialty_data)
    cur.executemany("INSERT INTO chemical_segment_sales VALUES (?, ?);", chemical_data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database should be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)
