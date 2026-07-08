import argparse
import sqlite3
import os
from datetime import date

"""
Synthetic Database Generator (Initial Version)
--------------------------------------------
This script builds the minimal SQLite schema needed to answer the target
financial-domain question:

    "What percentage of doors in the wholesale segment as of April 3, 2010 were
    in the Europe geography?"

The only fact required is the number of "doors" (points of sale) by geography
for the wholesale segment on the reference date.  Consequently, a single table
is sufficient.

Schema
======
wholesale_doors
    location   TEXT (primary key) — geographic area name
    doors      INTEGER            — number of doors in that geography
    as_of      DATE              — snapshot date (ISO-8601 string)

Only the snapshot dated 2010-04-03 is included.  Extra dates/rows will be added
later in the augmented version.
"""

def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create schema from scratch
    cur.execute("DROP TABLE IF EXISTS wholesale_doors")
    cur.execute(
        """
        CREATE TABLE wholesale_doors(
            location TEXT PRIMARY KEY,
            doors    INTEGER NOT NULL,
            as_of    DATE    NOT NULL
        )
        """
    )

    snapshot_date = date(2010, 4, 3).isoformat()  # "2010-04-03"

    rows = [
        ("United States and Canada", 4402, snapshot_date),
        ("Europe",                    4421, snapshot_date),
        ("Japan",                     117,  snapshot_date),
        ("Total",                     8940, snapshot_date),
    ]

    cur.executemany(
        "INSERT INTO wholesale_doors(location, doors, as_of) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database with wholesale door counts"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()