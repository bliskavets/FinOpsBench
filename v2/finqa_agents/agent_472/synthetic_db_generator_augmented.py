import argparse
import os
import random
import sqlite3
from itertools import count

# ---------------------------------------------------------------------------
# Synthetic DB (Augmented) Generator
# ---------------------------------------------------------------------------
# This script builds a richer schema than the minimal version used earlier.
# The goal is to add complexity (additional tables, relationships and rows
# that are irrelevant for the final answer) while preserving the critical
# information path that leads to the correct calculation of the percentage of
# facilities that are owned by the company.
# ---------------------------------------------------------------------------

ACTIVE_SEGMENTS = [
    ("Corrugated Packaging", True, {"owned": 112, "leased": 61}),
    ("Consumer Packaging", True, {"owned": 84, "leased": 55}),
    ("Corporate and Significant Regional Offices", True, {"owned": 0, "leased": 10}),
]

# Extra (decoy) segments – they inflate the DB size / complexity but are
# flagged as inactive so the official tools will ignore them.
DECOY_SEGMENTS = [
    ("Logistics", False, {"owned": 5, "leased": 25}),
    ("R&D Joint Ventures", False, {"owned": 2, "leased": 8}),
]

REGIONS = [
    "North America",
    "South America",
    "Europe",
    "Asia",
    "Australia",
]


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def create_schema(cur):
    """Create all tables for the augmented database."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            is_active   INTEGER NOT NULL             -- 1 = included in official KPIs, 0 = excluded
        );

        CREATE TABLE regions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );

        CREATE TABLE facilities (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id      INTEGER NOT NULL,
            region_id       INTEGER NOT NULL,
            code            TEXT NOT NULL UNIQUE,   -- artificial facility code
            ownership_type  TEXT NOT NULL CHECK (ownership_type IN ('owned','leased')),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (region_id)  REFERENCES regions(id)
        );
        """
    )


def seed_reference_tables(cur):
    """Insert rows into segments & regions tables."""
    for name, active, _ in ACTIVE_SEGMENTS + DECOY_SEGMENTS:
        cur.execute(
            "INSERT INTO segments (name, is_active) VALUES (?, ?);",
            (name, int(active)),
        )

    for reg in REGIONS:
        cur.execute("INSERT INTO regions (name) VALUES (?)", (reg,))


def seed_facilities(cur):
    """Populate the facilities table row-by-row according to per-segment counts."""
    # Helper: fetch segment_id & random region_id
    cur.execute("SELECT id, name FROM segments")
    seg_rows = {name: seg_id for seg_id, name in cur.fetchall()}

    cur.execute("SELECT id FROM regions")
    region_ids = [row[0] for row in cur.fetchall()]

    code_counter = count(start=1)

    def _bulk_insert(segment_name: str, counts: dict, is_active: bool):
        seg_id = seg_rows[segment_name]
        for ownership_type, qty in counts.items():
            for _ in range(qty):
                facility_code = f"{segment_name[:3].upper()}-{next(code_counter):05d}"
                region_id = random.choice(region_ids)
                cur.execute(
                    """
                    INSERT INTO facilities (segment_id, region_id, code, ownership_type)
                    VALUES (?,?,?,?);
                    """,
                    (seg_id, region_id, facility_code, ownership_type),
                )

    # Insert active segments first (critical for the answer)
    for name, active, counts in ACTIVE_SEGMENTS:
        _bulk_insert(name, counts, active)

    # Insert decoy segments afterwards
    for name, active, counts in DECOY_SEGMENTS:
        _bulk_insert(name, counts, active)


# ---------------------------------------------------------------------------
# Public entry-point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    # Start fresh each time for determinism in tests
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seed_reference_tables(cur)
    seed_facilities(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("Synthetic (Augmented) DB generator for the facilities scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
