import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
-------------------------
This script builds a *minimal* SQLite database that contains exactly the
pieces of structured information required to compute the answer for the
question:
    "As of December 31 2013 what was the percentage of the proved undeveloped
     reserves in the US?"

Schema (v1 – non-augmented):
    reserves
        year            INTEGER  -- calendar year that the figure refers to
        region          TEXT     -- geographical area (e.g. 'US', 'Canada', 'Total')
        reserve_type    TEXT     -- classification of reserves (only
                                     'proved_undeveloped' is needed here)
        amount_mmboe    INTEGER  -- quantity expressed in million barrels of
                                     oil equivalent (MMBOE)

Only a handful of rows are inserted – the ones that appear in the source
financial statement fragment – so that the answer can be derived strictly
from the database content.
"""

DATA_ROWS = [
    # year, region, reserve_type, amount_mmboe
    (2013, "US",     "proved_undeveloped", 258),
    (2013, "Canada", "proved_undeveloped", 443),
    (2013, "Total",  "proved_undeveloped", 701),

    # We also store the 2014 year-end values because they appear in the
    # narrative. They are *not* needed for the question but having them in the
    # DB makes the structure look more realistic.
    (2014, "US",     "proved_undeveloped", 305),
    (2014, "Canada", "proved_undeveloped", 384),
    (2014, "Total",  "proved_undeveloped", 689),
]


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reserves (
            year          INTEGER NOT NULL,
            region        TEXT    NOT NULL,
            reserve_type  TEXT    NOT NULL,
            amount_mmboe  INTEGER NOT NULL,
            PRIMARY KEY (year, region, reserve_type)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO reserves (year, region, reserve_type, amount_mmboe)
        VALUES (?, ?, ?, ?);
        """,
        DATA_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
