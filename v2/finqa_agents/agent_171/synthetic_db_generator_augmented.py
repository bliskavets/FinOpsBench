import argparse
import sqlite3
import os
from datetime import date, timedelta
import random

"""
Synthetic Database Generator – Augmented Version
================================================
This script builds a *richer* SQLite database that models Ralph-Lauren door
counts across multiple geographies, business segments and dates.  It retains
all the information needed to answer the original question:

    "What percentage of doors in the wholesale segment as of April 3, 2010
     were in the Europe geography?"

…but adds extra tables, fields and many distracting rows so that an agent must
navigate a more complex environment to locate the relevant values.

Schema
------
1. geography
    geo_id        INTEGER PK
    name          TEXT UNIQUE  – e.g. "Europe"
    region_group  TEXT          – higher-level grouping (noise)

2. business_segment
    segment_id    INTEGER PK
    name          TEXT UNIQUE  – e.g. "Wholesale", "Retail"

3. door_snapshot
    snapshot_id   INTEGER PK
    geo_id        INTEGER FK → geography(geo_id)
    segment_id    INTEGER FK → business_segment(segment_id)
    as_of         DATE         – ISO-8601 (YYYY-MM-DD)
    doors         INTEGER      – # of doors

The correct figures for (Europe, Wholesale, 2010-04-03) and the corresponding
worldwide "Total" are inserted exactly as they appear in the original
scenario.  Many additional rows for other dates, segments, and geographies are
inserted with synthetic/random values to obscure the relevant path.
"""

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

REFERENCE_DATE = date(2010, 4, 3)  # 2010-04-03

GEOGRAPHIES = [
    (1, "United States and Canada", "North America"),
    (2, "Europe", "EMEA"),
    (3, "Japan", "Asia"),
    (4, "Asia-Pacific", "Asia"),          # noise geo
    (5, "Latin America", "Americas"),     # noise geo
    (6, "Total", "Global"),               # aggregated row
]

SEGMENTS = [
    (1, "Wholesale"),
    (2, "Retail"),
    (3, "Licensing"),
]

# Core truth values needed for the answer
TRUTH_WHOLESALE_COUNTS_2010_04_03 = {
    "United States and Canada": 4402,
    "Europe": 4421,
    "Japan": 117,
    "Total": 8940,
}


# ----------------------------------------------------------------------------
# Generation functions
# ----------------------------------------------------------------------------

def random_door_count(base: int) -> int:
    """Return a random integer around *base* ±25% (for noise rows)."""
    delta = int(base * 0.25)
    return max(0, base + random.randint(-delta, delta))


def populate_core_truth(cur: sqlite3.Cursor):
    """Insert the essential rows that encode the ground-truth numbers."""
    for geo_name, doors in TRUTH_WHOLESALE_COUNTS_2010_04_03.items():
        # Fetch ids
        cur.execute("SELECT geo_id FROM geography WHERE name = ?", (geo_name,))
        geo_id = cur.fetchone()[0]
        cur.execute("SELECT segment_id FROM business_segment WHERE name = 'Wholesale'")
        segment_id = cur.fetchone()[0]

        cur.execute(
            """
            INSERT INTO door_snapshot(geo_id, segment_id, as_of, doors)
            VALUES (?, ?, ?, ?)
            """,
            (geo_id, segment_id, REFERENCE_DATE.isoformat(), doors),
        )


def populate_noise_rows(cur: sqlite3.Cursor):
    """Create many additional rows that are *not* needed for the answer."""

    # 1. Other segments (Retail, Licensing) for same date
    for geo_id, geo_name, _ in GEOGRAPHIES:
        for segment_name in ("Retail", "Licensing"):
            # Skip inserting a world-wide "Total" row for non-wholesale to make
            # things inconsistent and distractive.
            if geo_name == "Total" and segment_name != "Wholesale":
                continue

            cur.execute(
                "SELECT segment_id FROM business_segment WHERE name = ?",
                (segment_name,),
            )
            segment_id = cur.fetchone()[0]

            # Create a plausible but irrelevant door count
            base = TRUTH_WHOLESALE_COUNTS_2010_04_03.get(geo_name, 1000)
            doors = random_door_count(base)

            cur.execute(
                """
                INSERT INTO door_snapshot(geo_id, segment_id, as_of, doors)
                VALUES (?, ?, ?, ?)
                """,
                (
                    geo_id,
                    segment_id,
                    REFERENCE_DATE.isoformat(),
                    doors,
                ),
            )

    # 2. Other dates for all segments
    for year_offset in (-2, -1, 1, 2):  # 2008, 2009, 2011, 2012 equivalents
        new_date = (REFERENCE_DATE + timedelta(days=365 * year_offset)).isoformat()

        for geo_id, geo_name, _ in GEOGRAPHIES:
            for segment_id, segment_name in SEGMENTS:
                # Another random count based on some base value
                base = TRUTH_WHOLESALE_COUNTS_2010_04_03.get(geo_name, 1500)
                doors = random_door_count(base)

                cur.execute(
                    """
                    INSERT INTO door_snapshot(geo_id, segment_id, as_of, doors)
                    VALUES (?, ?, ?, ?)
                    """,
                    (geo_id, segment_id, new_date, doors),
                )


# ----------------------------------------------------------------------------
# Main build routine
# ----------------------------------------------------------------------------

def build_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old tables if they exist
    cur.executescript(
        """
        DROP TABLE IF EXISTS door_snapshot;
        DROP TABLE IF EXISTS geography;
        DROP TABLE IF EXISTS business_segment;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE geography(
            geo_id        INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL,
            region_group  TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE business_segment(
            segment_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE door_snapshot(
            snapshot_id INTEGER PRIMARY KEY,
            geo_id      INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            as_of       DATE    NOT NULL,
            doors       INTEGER NOT NULL,
            FOREIGN KEY(geo_id)     REFERENCES geography(geo_id),
            FOREIGN KEY(segment_id) REFERENCES business_segment(segment_id)
        )
        """
    )

    # Insert static reference data
    cur.executemany(
        "INSERT INTO geography(geo_id, name, region_group) VALUES (?,?,?)",
        GEOGRAPHIES,
    )

    cur.executemany(
        "INSERT INTO business_segment(segment_id, name) VALUES (?,?)",
        SEGMENTS,
    )

    # Populate core truth & noise
    populate_core_truth(cur)
    populate_noise_rows(cur)

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# Entry-point
# ----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with extra complexity"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to create the SQLite database",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
