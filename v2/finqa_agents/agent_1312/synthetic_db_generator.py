import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal SQLite database containing MST operating profit figures
    for the years 2011–2013 (in millions). Only the information needed to
    compute the requested average is stored, keeping the schema simple for the
    initial version of the environment.
    """
    # Remove the file if it already exists so that the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create table for the MST business segment financials
    cursor.execute(
        """
        CREATE TABLE mst_financials (
            year INTEGER PRIMARY KEY,
            operating_profit_mil REAL
        );
        """
    )

    # Insert the three years we care about
    financial_rows = [
        (2011, 645.0),
        (2012, 737.0),
        (2013, 905.0),
    ]

    cursor.executemany(
        "INSERT INTO mst_financials (year, operating_profit_mil) VALUES (?, ?);",
        financial_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)
