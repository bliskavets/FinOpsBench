import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a simple SQLite database with one table that stores ESPP issuance
    data for the years 2007‒2009. The data are taken directly from the scenario
    description so that downstream tools can query them.
    """
    # Make sure the directory exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so that the script is idempotent
    cur.execute("DROP TABLE IF EXISTS espp_issuances;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE espp_issuances (
            year INTEGER PRIMARY KEY,
            shares_issued INTEGER NOT NULL,
            weighted_avg_price REAL NOT NULL
        );
        """
    )

    # Insert the rows for 2007, 2008 and 2009
    records = [
        (2007, 20759, 37.25),
        (2008, 36836, 20.97),
        (2009, 65005, 12.78),
    ]
    cur.executemany(
        "INSERT INTO espp_issuances (year, shares_issued, weighted_avg_price) VALUES (?, ?, ?);",
        records,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)
