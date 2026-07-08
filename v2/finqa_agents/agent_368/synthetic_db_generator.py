import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite database that stores information about cash, cash equivalents
    and marketable securities held by foreign subsidiaries for different fiscal
    years.  Only the data relevant to the task (fiscal-year-end 2012 and 2011)
    is inserted here so that higher-level tools can retrieve the figures and
    compute the increase between the two years.
    """
    # Remove the database if it already exists so the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table: amount of cash held by foreign subsidiaries (in billions USD)
    cur.execute(
        """
        CREATE TABLE foreign_cash (
            fiscal_year INTEGER PRIMARY KEY,
            report_date TEXT NOT NULL,
            amount_billion REAL NOT NULL
        );
        """
    )

    # Insert the two figures taken from the scenario
    data = [
        (2012, "2012-09-29", 82.6),  # As of Sept 29, 2012
        (2011, "2011-09-24", 54.3),  # As of Sept 24, 2011
    ]
    cur.executemany("INSERT INTO foreign_cash VALUES (?, ?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite database necessary for the task"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    create_database(args.output)
