import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal sqlite database containing the data necessary to
    compute the operating profit margin for different years of the Theme Parks
    segment. Only the fields required by the current question are stored.
    """

    # Remove the file if it already exists to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: one row per year with the two metrics we need
    cur.execute(
        """
        CREATE TABLE theme_parks_financials (
            year INTEGER PRIMARY KEY,
            revenue REAL,                                -- in millions
            operating_income_before_depr_amort REAL      -- in millions
        );
        """
    )

    # Insert the values extracted from the scenario
    data = [
        (2013, 2235, 943),
        (2014, 2623, 1096),
        (2015, 3339, 1464)
    ]
    cur.executemany(
        "INSERT INTO theme_parks_financials (year, revenue, operating_income_before_depr_amort) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_database(args.output)
