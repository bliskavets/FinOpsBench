import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# synthetic_db_generator.py
# ---------------------------------------------------------------------------
# This script builds the initial (non-augmented) SQLite database that will be
# used by tools.py.  It only contains the minimal schema and data required to
# answer the target question:
#     "what was the average approximate vested performance share units from
#      2011 to 2013"
# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
# Table: performance_share_units
#   year           INTEGER   – fiscal year
#   vested_units   INTEGER   – vested performance share units for that year
#   category       TEXT      – string label (always "performance")
# ---------------------------------------------------------------------------
# Rows inserted (based on the scenario text):
#   2011 |  54208  | performance
#   2012 | 213000  | performance
#   2013 | 148000  | performance
# ---------------------------------------------------------------------------


def build_db(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Connect / create the database
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS performance_share_units")

    # Create the minimal table needed
    cur.execute(
        """
        CREATE TABLE performance_share_units (
            year           INTEGER NOT NULL,
            vested_units   INTEGER NOT NULL,
            category       TEXT    NOT NULL,
            PRIMARY KEY (year)
        )
        """
    )

    # Insert the data derived from the scenario description
    data = [
        (2011,  54208,  "performance"),
        (2012, 213000,  "performance"),
        (2013, 148000,  "performance"),
    ]
    cur.executemany(
        "INSERT INTO performance_share_units (year, vested_units, category) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()