import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script constructs a *richer* SQLite database than the minimal version
built in `synthetic_db_generator.py`.  The schema is expanded so that an
agent must navigate multiple tables (and potentially misleading rows) in
order to recover the figures needed to answer the question:

    "What is the difference between the statutory tax rate and the effective
     tax rate for international operations in 2018?"  (expected answer: 17.2%)

Key design choices for increased complexity:
1.  Separate tables for statutory and effective rates.
2.  Effective rates are stored per **operating segment** (international,
    domestic, overall, etc.) requiring a join via the `segments` lookup.
3.  Additional years/segments/jurisdictions are included to create noisy,
    irrelevant data that could mis-lead a less robust planning agent.
4.  A `tax_adjustments` table (unused for the answer) is added as an extra
    distraction.

Despite the added complexity, the required values are present *exactly* as
in the simple DB:
    • statutory rate (global) for 2017  -> 19.3
    • effective rate (international) for 2017 -> 36.5
The difference is therefore 17.2 percentage points.
"""

###############################
#  Synthetic source records   #
###############################

# Segments that will populate the `segments` table
SEGMENTS: List[str] = [
    "international",
    "domestic",
    "overall",
    "cloud_services",
    "hardware_operations",
]

# Statutory tax rates by (year, jurisdiction)
# Only the rows labelled jurisdiction == "global" are relevant to the answer.
STATUTORY_RATES: List[Tuple[int, str, float]] = [
    (2015, "global", 20.0),
    (2016, "global", 20.0),
    (2017, "global", 19.3),  # <- used
    (2018, "global", 19.0),
    (2019, "global", 21.0),
    # Irrelevant jurisdictions
    (2017, "us", 35.0),
    (2017, "singapore", 17.0),
    (2018, "us", 21.0),
]

# Effective tax rates by (year, segment)  
# The (2017, international) row is the one that matters.
EFFECTIVE_RATES: List[Tuple[int, str, float]] = [
    (2015, "international", 28.4),
    (2016, "international", 30.1),
    (2017, "international", 36.5),   # <- used
    (2018, "international", 22.0),
    (2019, "international", 24.3),
    # Other segments for noise
    (2017, "overall", 34.8),
    (2017, "domestic", 27.2),
    (2017, "cloud_services", 12.5),
]

# Tax adjustments (not required for the answer, serves only as distraction)
TAX_ADJUSTMENTS: List[Tuple[int, str, float]] = [
    (2017, "U.S. tax reform impact", 51.2),
    (2017, "Excess share-based comp benefit", -8.0),
    (2018, "Loss on disposition", -10.2),
]

###############################
#  Database construction      #
###############################

def build_db(db_path: str):
    """Create the SQLite database with the augmented schema and data."""
    # Overwrite any existing DB to keep generation idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Lookup table for operating segments
    cur.execute(
        """
        CREATE TABLE segments (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );
        """
    )

    # Populate segments
    cur.executemany("INSERT INTO segments (name) VALUES (?);", [(s,) for s in SEGMENTS])

    # 2. Table for statutory tax rates per jurisdiction
    cur.execute(
        """
        CREATE TABLE statutory_rates (
            year          INTEGER NOT NULL,
            jurisdiction  TEXT NOT NULL,
            rate          REAL NOT NULL,
            PRIMARY KEY (year, jurisdiction)
        );
        """
    )
    cur.executemany(
        "INSERT INTO statutory_rates (year, jurisdiction, rate) VALUES (?, ?, ?);",
        STATUTORY_RATES,
    )

    # 3. Table for effective tax rates per segment
    cur.execute(
        """
        CREATE TABLE effective_rates (
            year        INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            rate        REAL NOT NULL,
            PRIMARY KEY (year, segment_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # Resolve segment names to IDs for insertion
    cur.execute("SELECT segment_id, name FROM segments;")
    segment_lookup = {name: seg_id for seg_id, name in cur.fetchall()}
    effective_rows = [
        (year, segment_lookup[seg_name], rate) for year, seg_name, rate in EFFECTIVE_RATES
    ]
    cur.executemany(
        "INSERT INTO effective_rates (year, segment_id, rate) VALUES (?, ?, ?);",
        effective_rows,
    )

    # 4. Extra table for one-off adjustments (noise)
    cur.execute(
        """
        CREATE TABLE tax_adjustments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            description  TEXT,
            adjustment   REAL  -- basis points contribution (+/-)
        );
        """
    )
    cur.executemany(
        "INSERT INTO tax_adjustments (year, description, adjustment) VALUES (?, ?, ?);",
        TAX_ADJUSTMENTS,
    )

    conn.commit()
    conn.close()

###############################
#  CLI entry-point            #
###############################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database should be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
