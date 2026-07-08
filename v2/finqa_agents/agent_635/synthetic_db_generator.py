import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Creates the synthetic finance database with the minimal set of data
    required to answer the question.
    """
    # Remove the database if it already exists to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table: annual long-term debt maturities (amounts are in thousands)
    cur.execute(
        """
        CREATE TABLE long_term_debt_maturities (
            year INTEGER PRIMARY KEY,
            amount_in_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert the five rows from the scenario
    data = [
        (2009, 516019),
        (2010, 763036),
        (2011, 897367),
        (2012, 3625459),
        (2013, 579461),
    ]
    cur.executemany(
        "INSERT INTO long_term_debt_maturities (year, amount_in_thousands) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)
