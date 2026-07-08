import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py

Creates a simple SQLite data base with just enough information to
answer the question:
    "In 2011, what percentage of common stocks were issued from treasury
    stock from stock-option activity?"

We store three pieces of information for several fiscal years:
    1. total_authorized_shares – total shares of common stock authorised for
       future issuance under equity-compensation plans.
    2. shares_available_next_year – shares of common stock available during
       the next year for granting of options/awards (not used directly, but
       can be useful later for distraction or alternative calculations).
    3. shares_issued_from_treasury – shares issued from treasury stock in
       connection with stock-option exercise activity.

For 2011 the values are taken from the scenario text:
    total_authorized_shares    = 35,304,422
    shares_available_next_year = 33,775,543
    shares_issued_from_treasury =    731,336

Additional dummy data for 2009 and 2010 are inserted to make the database
look realistic, but their exact values are irrelevant for the answer.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the main table for equity-compensation statistics per year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_compensation (
            fiscal_year INTEGER PRIMARY KEY,
            total_authorized_shares INTEGER NOT NULL,
            shares_available_next_year INTEGER NOT NULL,
            shares_issued_from_treasury INTEGER NOT NULL
        );
        """
    )

    # Insert synthetic rows (if they are not already present)
    rows = [
        # year, total_authorized, available_next_year, issued_from_treasury
        (2009, 32500000, 31200000, 650000),
        (2010, 33250000, 32550000, 710000),
        # Realistic values extracted from scenario for 2011
        (2011, 35304422, 33775543, 731336),
    ]

    # Upsert logic – simple: delete existing rows for these years then insert
    cur.executemany("DELETE FROM equity_compensation WHERE fiscal_year = ?;",
                    [(r[0],) for r in rows])
    cur.executemany(
        "INSERT INTO equity_compensation VALUES (?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path where the SQLite database will be stored")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
