import argparse
import os
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic database generator (FIXED VERSION)
======================================================
The previous version failed when an *old* database file already existed that
contained an outdated schema without the `segment_id` column.  SQLite’s
`CREATE TABLE IF NOT EXISTS` simply re-uses the old table, so later `INSERT`s
referencing `segment_id` crashed with `OperationalError: no column named
segment_id`.

The fix is straightforward:
1.  If the target DB file already exists **delete it up-front** so a clean
    schema is always created.
2.  Keep the rest of the logic intact.

This script therefore guarantees an idempotent build of the richer database
needed for the augmented environment.
"""

################################################################################
# Constants — core figures required for the correct answer
################################################################################
TOTAL_MANAGED = {
    2015: 44620,
    2016: 47292,
    2017: 51410,
}

CIB_MANAGED = {
    2015: 5298,
    2016: 6334,   # 6334 / 47292 ≈ 13.4%
    2017: 4630,
}

# Extra years & segments purely for noise / distraction
NOISE_YEARS = [2014, 2018]
ADDITIONAL_SEGMENTS = [3, 4, 5]  # ids that will be inserted into `segments`

################################################################################
# Schema builders
################################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create all tables from scratch."""

    # Dimension: business segments
    cur.execute(
        """
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact: NII broken down by segment & accounting basis
    cur.execute(
        """
        CREATE TABLE net_interest_income (
            year        INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            basis       TEXT    NOT NULL,   -- managed / reported
            value       REAL    NOT NULL,   -- in millions USD
            PRIMARY KEY (year, segment_id, basis),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # Distraction tables --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE average_interest_earning_assets (
            year        INTEGER,
            segment_id  INTEGER,
            value       REAL,
            PRIMARY KEY (year, segment_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE exchange_rates (
            currency TEXT PRIMARY KEY,
            usd_rate REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE headlines (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER,
            headline TEXT
        );
        """
    )

################################################################################
# Seeding helpers
################################################################################

def seed_segments(cur: sqlite3.Cursor):
    segments = [
        (1, "Firmwide"),
        (2, "CIB Markets"),
        (3, "Consumer Banking"),
        (4, "Asset & Wealth Management"),
        (5, "Corporate/Other"),
    ]
    cur.executemany("INSERT INTO segments(id, name) VALUES (?, ?);", segments)


def seed_net_interest_income(cur: sqlite3.Cursor):
    # Firmwide managed basis
    cur.executemany(
        "INSERT INTO net_interest_income(year, segment_id, basis, value) VALUES (?, 1, 'managed', ?);",
        [(y, v) for y, v in TOTAL_MANAGED.items()],
    )

    # CIB Markets managed basis
    cur.executemany(
        "INSERT INTO net_interest_income(year, segment_id, basis, value) VALUES (?, 2, 'managed', ?);",
        [(y, v) for y, v in CIB_MANAGED.items()],
    )

    # Add reported basis variants (noise)
    for year in TOTAL_MANAGED:
        cur.execute(
            "INSERT INTO net_interest_income(year, segment_id, basis, value) VALUES (?, 1, 'reported', ?);",
            (year, TOTAL_MANAGED[year] * random.uniform(0.97, 1.03)),
        )
        cur.execute(
            "INSERT INTO net_interest_income(year, segment_id, basis, value) VALUES (?, 2, 'reported', ?);",
            (year, CIB_MANAGED[year] * random.uniform(0.95, 1.05)),
        )

    # Additional noise rows
    for year in NOISE_YEARS:
        # Firmwide
        for basis in ["managed", "reported"]:
            cur.execute(
                "INSERT INTO net_interest_income(year, segment_id, basis, value) VALUES (?, 1, ?, ?);",
                (year, basis, random.uniform(40000, 52000)),
            )
        # Other segments
        for seg_id in ADDITIONAL_SEGMENTS:
            for basis in ["managed", "reported"]:
                cur.execute(
                    "INSERT INTO net_interest_income(year, segment_id, basis, value) VALUES (?, ?, ?, ?);",
                    (year, seg_id, basis, random.uniform(1000, 15000)),
                )


def seed_auxiliary_tables(cur: sqlite3.Cursor):
    # average_interest_earning_assets
    for year in range(2014, 2019):
        for seg_id in range(1, 6):
            cur.execute(
                "INSERT INTO average_interest_earning_assets(year, segment_id, value) VALUES (?, ?, ?);",
                (year, seg_id, random.uniform(100000, 2500000)),
            )

    # exchange_rates
    fx_rows = [
        ("EUR", 0.91),
        ("GBP", 0.78),
        ("JPY", 144.2),
        ("AUD", 1.51),
    ]
    cur.executemany("INSERT INTO exchange_rates(currency, usd_rate) VALUES (?, ?);", fx_rows)

    # headlines
    headlines = [
        (2016, "JPMorgan launches new fintech incubator."),
        (2016, "CIB Markets sees strong growth in fixed-income trading."),
        (2017, "Consumer Banking segment expands digital offerings."),
        (2015, "Asset & Wealth Management eyes Asian market."),
    ]
    cur.executemany("INSERT INTO headlines(year, headline) VALUES (?, ?);", headlines)

################################################################################
# Main creator
################################################################################

def create_database(db_path: str) -> None:
    # Ensure directory exists & remove stale DB
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists():
        db_file.unlink()  # delete old file to avoid schema conflicts

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seed_segments(cur)
    seed_net_interest_income(cur)
    seed_auxiliary_tables(cur)

    conn.commit()
    conn.close()

################################################################################
# CLI entry-point
################################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the augmented finance synthetic DB (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)
