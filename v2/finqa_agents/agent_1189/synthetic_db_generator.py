import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a lightweight SQLite database that contains only the
# information required to answer the question:
#     "Considering the years 2013 and 2012, what is the variation observed in
#      the expected return on plan assets, in millions?"
#
# The database will consist of the following single table:
#   pension_expected_returns
#       year INTEGER PRIMARY KEY
#       expected_return_millions INTEGER  -- signed integer, negative values
#
# For completeness, we populate the table with data for 2011-2013 even though
# only the 2012 and 2013 rows are needed. Additional rows can easily be added
# if desired, but are not necessary for the minimal environment.
# -----------------------------------------------------------------------------

def create_and_populate_db(db_path: Path):
    """Creates the SQLite DB and populates it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to ensure idempotency when regenerating the DB
    cur.execute("DROP TABLE IF EXISTS pension_expected_returns;")

    # Create the table structure
    cur.execute(
        """
        CREATE TABLE pension_expected_returns (
            year INTEGER PRIMARY KEY,
            expected_return_millions INTEGER
        );
        """
    )

    # Insert the synthetic rows.  Numbers are taken directly from the scenario
    # (values already expressed in millions)
    rows = [
        (2011, -972),   # 2011 value from the disclosure
        (2012, -970),   # 2012 value
        (2013, -1097),  # 2013 value
    ]

    cur.executemany(
        "INSERT INTO pension_expected_returns (year, expected_return_millions) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for expected return analysis.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite DB file path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    create_and_populate_db(db_path)


if __name__ == "__main__":
    main()
