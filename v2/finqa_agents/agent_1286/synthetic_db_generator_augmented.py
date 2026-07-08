import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This augmented DB generator purposefully creates a more complex schema than
`synthetic_db_generator.py` in order to increase the number of hops an agent
needs to traverse before it can recover the numbers that are required to
answer the question:

    "What percentage of specialty businesses sales were due to chemicals sales
    in 2004?"

The required path now looks like this:

1. Query the `segments` table to obtain the *id* of the "Specialty Businesses &
   Other" segment.
2. Using that `segment_id`, obtain the 2004 sales figure from
   `segment_year_sales`.
3. Query the `business_units` table for the id of the "Chemicals" unit.
4. Using that `business_unit_id`, obtain the 2004 sales figure from
   `business_unit_year_sales`.
5. Calculate chemicals-to-segment percentage.

A variety of unrelated segments, business units and yearly data are also
inserted so that the DB is noisy and the "obvious" one-hop path is hidden.
"""

DB_FILE_NAME = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper data construction
# ---------------------------------------------------------------------------

def _insert_many(cur, stmt: str, rows: List[Tuple]):
    """Helper around `executemany` with commit."""
    cur.executemany(stmt, rows)


# ---------------------------------------------------------------------------
# Main DB creation routine
# ---------------------------------------------------------------------------

def create_augmented_database(path: str = DB_FILE_NAME):
    # Ensure idempotency: remove pre-existing file
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE segments (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE business_units (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER NOT NULL,
            name        TEXT NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        /* Yearly aggregated sales per segment (in millions of USD) */
        CREATE TABLE segment_year_sales (
            segment_id      INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            sales_millions  REAL NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        /* Yearly sales per business unit (in millions of USD) */
        CREATE TABLE business_unit_year_sales (
            business_unit_id    INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            sales_millions      REAL NOT NULL,
            PRIMARY KEY (business_unit_id, year),
            FOREIGN KEY (business_unit_id) REFERENCES business_units(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate reference data
    # ---------------------------------------------------------------------

    segments = [
        ("Specialty Businesses & Other",),
        ("Wood Products",),
        ("Papers",),
        ("Industrial Packaging",),
    ]
    _insert_many(cur, "INSERT INTO segments(name) VALUES (?);", segments)

    # Fetch the auto-generated IDs to be used below -----------------------
    cur.execute("SELECT id, name FROM segments;")
    seg_id_lookup = {name: _id for _id, name in cur.fetchall()}

    bu_rows = [
        # Business units for Specialty Businesses
        (seg_id_lookup["Specialty Businesses & Other"], "Chemicals"),
        (seg_id_lookup["Specialty Businesses & Other"], "European Distribution"),
        (seg_id_lookup["Specialty Businesses & Other"], "Decorative Products"),
        # Business units for Wood
        (seg_id_lookup["Wood Products"], "Lumber"),
        (seg_id_lookup["Wood Products"], "Plywood"),
        # An extra noisy unit
        (seg_id_lookup["Papers"], "Printing Papers"),
    ]
    _insert_many(cur, "INSERT INTO business_units(segment_id, name) VALUES (?, ?);", bu_rows)

    # Fetch business unit IDs
    cur.execute("SELECT id, name FROM business_units;")
    bu_id_lookup = {name: _id for _id, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Synthetic yearly sales numbers (all in millions USD) -----------------
    # We only *need* the 2004 data points but add noise for more years/unit.
    # ---------------------------------------------------------------------

    segment_sales = [
        # Specialty Businesses & Other (true values we care about)
        (seg_id_lookup["Specialty Businesses & Other"], 2003, 1235.0),
        (seg_id_lookup["Specialty Businesses & Other"], 2004, 1120.0),
        (seg_id_lookup["Specialty Businesses & Other"], 2005, 915.0),
        # Wood Products — irrelevant noise
        (seg_id_lookup["Wood Products"], 2003, 1300.0),
        (seg_id_lookup["Wood Products"], 2004, 1500.0),
        (seg_id_lookup["Wood Products"], 2005, 1600.0),
        # Papers — more noise
        (seg_id_lookup["Papers"], 2004, 2100.0),
    ]

    business_unit_sales = [
        # Chemicals unit — true values we care about
        (bu_id_lookup["Chemicals"], 2003, 625.0),
        (bu_id_lookup["Chemicals"], 2004, 672.0),
        (bu_id_lookup["Chemicals"], 2005, 692.0),
        # European Distribution (noise)
        (bu_id_lookup["European Distribution"], 2004, 448.0),
        # Decorative Products (noise)
        (bu_id_lookup["Decorative Products"], 2004, 144.0),
        # Lumber (noise)
        (bu_id_lookup["Lumber"], 2004, 1000.0),
        # Plywood (noise)
        (bu_id_lookup["Plywood"], 2004, 500.0),
    ]

    _insert_many(cur, "INSERT INTO segment_year_sales VALUES (?, ?, ?);", segment_sales)
    _insert_many(cur, "INSERT INTO business_unit_year_sales VALUES (?, ?, ?);", business_unit_sales)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point -----------------------------------------------------------
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_FILE_NAME,
        help="Path where the synthetic SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
