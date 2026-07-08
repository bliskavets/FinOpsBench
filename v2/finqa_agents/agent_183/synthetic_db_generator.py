import argparse
import sqlite3
from pathlib import Path

"""
This script creates a tiny synthetic sqlite database that contains exactly the
information required to compute the percentage of square-footage located in the
United States for the company’s major facilities as of December 31, 2016.

Schema
------
Table: facilities
    id                INTEGER PRIMARY KEY AUTOINCREMENT
    facility_type     TEXT            -- e.g. "owned" / "leased"
    region            TEXT            -- "United States" / "Other Countries"
    square_feet_mil   REAL            -- square feet expressed in millions
    as_of_date        TEXT            -- ISO date, here "2016-12-31"

Only four rows are needed (owned-US, owned-Other, leased-US, leased-Other).
We nevertheless store the "as_of_date" field so that future augmentations can
contain data for multiple dates while using the same schema.
"""

def create_database(db_path: Path):
    # Connect and create table
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_type TEXT NOT NULL,
            region TEXT NOT NULL,
            square_feet_mil REAL NOT NULL,
            as_of_date TEXT NOT NULL
        );
        """
    )

    # Clear any existing rows for deterministic regeneration
    cur.execute("DELETE FROM facilities;")

    # Insert synthetic rows (numbers copied from the scenario’s markdown table)
    data = [
        ("owned",  "United States", 31.5, "2016-12-31"),
        ("owned",  "Other Countries", 19.2, "2016-12-31"),
        ("leased", "United States",  2.5, "2016-12-31"),
        ("leased", "Other Countries",  7.1, "2016-12-31"),
    ]
    cur.executemany(
        "INSERT INTO facilities (facility_type, region, square_feet_mil, as_of_date) VALUES (?,?,?,?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB for facilities data")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)

if __name__ == "__main__":
    main()