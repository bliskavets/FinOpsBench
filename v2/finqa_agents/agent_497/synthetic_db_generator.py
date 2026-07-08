import argparse
import sqlite3
import os


def create_tables(conn: sqlite3.Connection):
    """Create the minimal set of tables needed for the task."""
    cur = conn.cursor()

    # Table holding yearly amortization expense for finite-lived intangible assets
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortization_expense (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    # Table describing credit facilities entered into by the company
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_facility (
            facility_id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount_million REAL NOT NULL
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert only the rows required to answer the question."""
    cur = conn.cursor()

    # Amortization expense table – we insert the five succeeding years that were
    # disclosed in the narrative.
    amortization_rows = [
        (2010, 160.0),
        (2011, 157.0),
        (2012, 156.0),
        (2013, 155.0),
        (2014, 149.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO amortization_expense (year, amount_million) VALUES (?, ?);",
        amortization_rows,
    )

    # Credit facility – the unsecured revolving credit facility established in 2007
    # had a size of $2.5 billion, which we store in millions to keep the same unit
    # convention as the amortization table.
    facility_description = "Five-year unsecured revolving credit facility entered August 2007"
    facility_amount_million = 2500.0  # 2.5 billion expressed in millions

    cur.execute(
        "INSERT OR REPLACE INTO credit_facility (description, amount_million) VALUES (?, ?);",
        (facility_description, facility_amount_million),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the BlackRock amortization question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    # Ensure the directory exists (helpful when running inside contest harnesses)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
