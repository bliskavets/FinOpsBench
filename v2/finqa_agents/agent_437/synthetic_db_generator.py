import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator for the collateralized agreements scenario.
This script is deliberately minimal for the *initial* environment.   
It creates a single table that stores, in millions, the carrying value of
various collateralized agreement / financing categories for two fiscal
years (2011 and 2012).  Only the data required to compute the change in
"securities purchased under agreements to resell" is inserted, but the
schema is generic enough to be extended later (in the augmented version).

Table: collateralized_values
---------------------------------------------------------------------
category TEXT        -- e.g., "securities purchased under agreements to resell"
year     INTEGER     -- 4-digit fiscal year, e.g., 2012
amount   INTEGER     -- value in millions of USD
PRIMARY KEY (category, year)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collateralized_values (
            category TEXT NOT NULL,
            year     INTEGER NOT NULL,
            amount   INTEGER NOT NULL,
            PRIMARY KEY (category, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        (
            "securities purchased under agreements to resell",
            2012,
            141334,
        ),
        (
            "securities purchased under agreements to resell",
            2011,
            187789,
        ),
        # Insert a few extra rows (not necessary for the answer but make the table realistic)
        (
            "securities borrowed",
            2012,
            136893,
        ),
        (
            "securities borrowed",
            2011,
            153341,
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO collateralized_values (category, year, amount)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite database for collateralized agreements question."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    # Ensure output directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Overwrite any existing DB to keep generation idempotent

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
