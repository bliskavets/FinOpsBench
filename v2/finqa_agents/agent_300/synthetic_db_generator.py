import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create an SQLite database that holds the debt maturity schedule needed
    to compute the portion of obligations due within the next 12 months.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS maturities;")
    cur.execute("DROP TABLE IF EXISTS totals;")

    # Table with the maturity schedule (figures are in thousands of dollars)
    cur.execute(
        """
        CREATE TABLE maturities (
            year_label TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert the maturity schedule extracted from the scenario
    maturity_rows = [
        ("2011", 74896),
        ("2012", 625884),
        ("2013", 618),
        ("2014", 1750479),
        ("2015", 600489),
        ("thereafter", 2541858),
    ]

    cur.executemany("INSERT INTO maturities (year_label, amount_thousands) VALUES (?, ?);", maturity_rows)

    # A separate table to hold the aggregate total cash obligations (in thousands)
    cur.execute(
        """
        CREATE TABLE totals (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            total_cash_obligations INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        "INSERT INTO totals (id, total_cash_obligations) VALUES (1, ?);",
        (5594224,),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
