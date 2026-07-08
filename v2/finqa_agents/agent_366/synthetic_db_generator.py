import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic database generator (basic version)
# --------------------------------------------------------------------------------------
# This script builds the minimal database schema needed to compute
# the growth in benefit payments between 2011 and 2012.
# --------------------------------------------------------------------------------------
# Schema created
#   Table: benefit_payments
#       year   INTEGER  PRIMARY KEY
#       amount REAL     -- in thousands, as presented in the source disclosure
# --------------------------------------------------------------------------------------
# Data inserted (amounts are the same as in the disclosure table):
#   2010 – 2714
#   2011 – 3028
#   2012 – 3369
#   2013 – 3660
#   2014 – 4019
#   2015 – 22686   (the odd multi-year row is treated as 2015 for simplicity)
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benefit_payments (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL   -- stored in thousands
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    data = [
        (2010, 2714.0),
        (2011, 3028.0),
        (2012, 3369.0),
        (2013, 3660.0),
        (2014, 4019.0),
        (2015, 22686.0),  # row labelled "2015 2013 2019" condensed to 2015
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO benefit_payments (year, amount) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database with benefit payment data"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic finance DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
