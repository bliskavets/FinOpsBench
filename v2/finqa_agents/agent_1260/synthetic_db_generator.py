import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create an SQLite database modelling the debit valuation adjustment (DVA) sensitivity table.

    The database will contain exactly the entities required to answer the task:
        - Table: dva_sensitivity
            Columns:
                year INTEGER PRIMARY KEY  -- Calendar year (e.g., 2011, 2012)
                sensitivity_millions REAL -- Sensitivity value to a one-basis-point increase in JPMorgan Chase's credit spread (in millions)
    """

    # If a database already exists at the target location, remove it to start from scratch
    if os.path.exists(db_path):
        os.remove(db_path)

    # Establish connection and create table
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE dva_sensitivity (
            year INTEGER PRIMARY KEY,
            sensitivity_millions REAL NOT NULL
        );
        """
    )

    # Insert the two records needed for the question
    data = [
        (2011, 35.0),  # December 31, 2011 value (in millions)
        (2012, 34.0),  # December 31, 2012 value (in millions)
    ]

    cur.executemany("INSERT INTO dva_sensitivity (year, sensitivity_millions) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the DVA sensitivity task.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created. Defaults to 'synthetic_finance.db'.",
    )
    args = parser.parse_args()

    create_database(args.output)
