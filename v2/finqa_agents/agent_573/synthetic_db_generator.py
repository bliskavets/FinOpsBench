import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the SQLite database and populate it with the minimal data needed
    to answer the question about CIB markets net interest income share in 2016."""

    # Ensure the folder exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Connect to (or create) the SQLite DB
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table that stores the figures we need
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_interest_income (
            year INTEGER PRIMARY KEY,
            total_managed REAL,      -- total net interest income (managed basis)
            cib_markets REAL         -- CIB markets net interest income
        );
        """
    )

    # Insert the three years of data provided in the scenario
    data = [
        (2015, 44620, 5298),
        (2016, 47292, 6334),  # 6334 / 47292 ≈ 13.4%
        (2017, 51410, 4630),
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO net_interest_income (year, total_managed, cib_markets)
           VALUES (?, ?, ?);""",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_database(args.output)
