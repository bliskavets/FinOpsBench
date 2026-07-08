import argparse
import sqlite3
import os

"""
Synthetic database generator for the industrial properties rent statistics.
The schema is minimal – only the information necessary to answer the task
is stored.  One table "warehouse_rent_stats" keeps the historical occupancy
rate and average annual rent per square foot for each year.

Columns:
  year              INTEGER  -- calendar year (unique)
  occupancy_rate    REAL     -- percentage value, e.g. 96.9 means 96.9%
  avg_rent_psf      REAL     -- average annual rent per square foot in USD

Only the five years shown in the scenario are inserted.
"""

def create_database(db_path: str):
    # Remove pre-existing database for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create the table
    cursor.execute(
        """
        CREATE TABLE warehouse_rent_stats (
            year INTEGER PRIMARY KEY,
            occupancy_rate REAL NOT NULL,
            avg_rent_psf  REAL NOT NULL
        );
        """
    )

    # Insert the synthetic records
    records = [
        # year, occupancy_rate, avg_rent_psf
        (2002, 100.0, 3.89),
        (2003,  88.0, 3.86),
        (2004,  88.0, 3.96),
        (2005, 100.0, 4.19),
        (2006,  96.9, 4.17),
    ]
    cursor.executemany(
        "INSERT INTO warehouse_rent_stats (year, occupancy_rate, avg_rent_psf) VALUES (?, ?, ?);",
        records,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
