import argparse
import sqlite3
import os

"""
Synthetic database generator for the basic environment.
Creates a minimal SQLite database containing the auction-rate securities (ARS)
fair-value roll-forward that is necessary to compute the percent change from
2008 to 2009.
"""

def create_schema(conn: sqlite3.Connection):
    """Create the tables required for the task."""
    cur = conn.cursor()
    # Table containing year-end fair values (in millions) for ARS level-3 inputs
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ars_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value REAL NOT NULL -- value in millions USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the data points that the task depends on."""
    cur = conn.cursor()
    data = [
        (2008, 192.0),
        (2009, 180.0),
        # We include 2010 as well even though it is not required for the answer
        # so that the database looks a bit more realistic.
        (2010, 106.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO ars_fair_values (year, fair_value) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    db_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
