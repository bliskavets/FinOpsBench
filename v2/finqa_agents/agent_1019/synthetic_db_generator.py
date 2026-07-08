import argparse
import os
import sqlite3


def generate_db(db_path: str):
    """Create a synthetic SQLite database that contains facility space information
    extracted from the scenario's square-feet table. The structure is minimal –
    only what is required to be able to compute the requested percentage.

    Schema
    ------
    facility_space
        facility_type           TEXT   -- e.g. 'owned', 'leased', 'total'
        region                  TEXT   -- e.g. 'United States', 'Other Countries'
        square_feet_millions    REAL   -- value in millions of square feet
    """

    # Delete pre-existing DB to make the script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE facility_space (
            facility_type TEXT NOT NULL,
            region TEXT NOT NULL,
            square_feet_millions REAL NOT NULL,
            PRIMARY KEY (facility_type, region)
        );
        """
    )

    # Data derived from the table in the scenario
    data = [
        ("owned", "United States", 31.5),
        ("owned", "Other Countries", 19.2),
        ("leased", "United States", 2.5),
        ("leased", "Other Countries", 7.1),
        ("total", "United States", 34.0),
        ("total", "Other Countries", 26.3),
        # Global totals – not strictly necessary for the current question but
        # make the table a bit more realistic
        ("owned", "Global", 50.7),
        ("leased", "Global", 9.6),
        ("total", "Global", 60.3),
    ]

    cur.executemany(
        "INSERT INTO facility_space (facility_type, region, square_feet_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for facility space scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    generate_db(args.output)
