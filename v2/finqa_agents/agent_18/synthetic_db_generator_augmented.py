import argparse
import os
import random
import sqlite3
from typing import Dict, List, Tuple

###############################################################################
# Utility helpers
###############################################################################

def recreate_database(db_path: str) -> sqlite3.Connection:
    """(Re-)create the SQLite database located at *db_path* and return a live
    connection handle.  If a file already exists we **delete** it up-front so
    that consecutive runs are reproducible/deterministic.
    """
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

###############################################################################
# Schema generation
###############################################################################

def generate_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Region catalogue – used as an FK target by many tables
    cur.execute(
        """
        CREATE TABLE regions (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE NOT NULL
        );
        """
    )

    # Canonical list of *physical* facilities (1 row == 1 plant/warehouse)
    cur.execute(
        """
        CREATE TABLE facilities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id     INTEGER NOT NULL REFERENCES regions(id),
            facility_code TEXT UNIQUE NOT NULL,   -- e.g. "US_FAC_0042"
            built_year    INTEGER NOT NULL,
            facility_type TEXT NOT NULL           -- "Manufacturing", "Warehouse", ...
        );
        """
    )

    # Ownership snapshots: a facility can change ownership across years.  The
    # (facility_id, year) pair is unique.
    cur.execute(
        """
        CREATE TABLE ownership_status (
            facility_id INTEGER NOT NULL REFERENCES facilities(id),
            year        INTEGER NOT NULL,
            ownership   TEXT CHECK( ownership IN ('Owned','Leased') ) NOT NULL,
            PRIMARY KEY (facility_id, year)
        );
        """
    )

    # Distractor table: completely irrelevant to the task
    cur.execute(
        """
        CREATE TABLE legal_cases (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id   INTEGER REFERENCES regions(id),
            opened_on   TEXT,
            resolved_on TEXT,
            status      TEXT
        );
        """
    )

    conn.commit()

###############################################################################
# Data population helpers
###############################################################################

REGIONS: List[str] = [
    "United States",
    "Canada",
    "Europe",
    "Rest of World",
]

# Ground-truth counts for 2017 (the year referenced in the question)
TARGET_2017_COUNTS: Dict[Tuple[str, str], int] = {
    ("United States", "Owned"): 41,
    ("United States", "Leased"): 1,
    ("Canada", "Owned"): 2,
    ("Canada", "Leased"): 0,
    ("Europe", "Owned"): 11,
    ("Europe", "Leased"): 0,
    ("Rest of World", "Owned"): 26,
    ("Rest of World", "Leased"): 2,
}

# Deterministic randomness so that the database is repeatable
RNG = random.Random(7)


def _insert_regions(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert regions and return a mapping *name -> id*."""
    cur = conn.cursor()
    mapping: Dict[str, int] = {}
    for name in REGIONS:
        cur.execute("INSERT INTO regions(name) VALUES (?);", (name,))
        mapping[name] = cur.lastrowid
    conn.commit()
    return mapping


def _generate_facility_code(region_prefix: str, serial: int) -> str:
    return f"{region_prefix}_FAC_{serial:04d}"


def _populate_facilities(conn: sqlite3.Connection, region_ids: Dict[str, int]):
    """Create **physical** facilities with the 2017 ownership counts matching
    *TARGET_2017_COUNTS*.  For additional complexity we also add:
        • Facilities that only existed before/after 2017
        • Ownership that flips across years (leased -> owned, etc.)
    None of those extra records affect the 2017 snapshot used to answer the
    question, yet they add noise for the agent.
    """
    cur = conn.cursor()
    facility_serials: Dict[str, int] = {r: 1 for r in REGIONS}

    # Helper for bulk inserting ownership rows
    def _add_ownership_rows(f_id: int, ownership_2017: str):
        # 2015 & 2016 random ownership
        for year in (2015, 2016):
            own = RNG.choice(["Owned", "Leased"])
            cur.execute(
                "INSERT INTO ownership_status(facility_id, year, ownership) VALUES (?,?,?);",
                (f_id, year, own),
            )
        # 2017 – the ground-truth value!
        cur.execute(
            "INSERT INTO ownership_status(facility_id, year, ownership) VALUES (?,?,?);",
            (f_id, 2017, ownership_2017),
        )
        # 2018 & 2019 random, possibly flipped
        for year in (2018, 2019):
            own = RNG.choice(["Owned", "Leased"])
            cur.execute(
                "INSERT INTO ownership_status(facility_id, year, ownership) VALUES (?,?,?);",
                (f_id, year, own),
            )

    # Create facilities for the 2017 snapshot exactly matching the counts
    for (region_name, ownership_2017), count in TARGET_2017_COUNTS.items():
        region_prefix = region_name.split()[0].upper()  # crude prefix, e.g. "UNITED"/"CANADA"
        for _ in range(count):
            code = _generate_facility_code(region_prefix, facility_serials[region_name])
            facility_serials[region_name] += 1
            built_year = RNG.choice(range(1980, 2017))
            facility_type = RNG.choice(["Manufacturing", "Processing", "Warehouse"])
            cur.execute(
                "INSERT INTO facilities(region_id, facility_code, built_year, facility_type) VALUES (?,?,?,?);",
                (region_ids[region_name], code, built_year, facility_type),
            )
            fac_id = cur.lastrowid
            _add_ownership_rows(fac_id, ownership_2017)

    # Add *extra* facilities that only appear in 2018-2019 (distractors)
    for region_name in REGIONS:
        region_prefix = region_name.split()[0].upper()
        for _ in range(RNG.randint(5, 12)):
            code = _generate_facility_code(region_prefix, facility_serials[region_name])
            facility_serials[region_name] += 1
            built_year = RNG.choice(range(2017, 2019))  # built after 2017 -> not in snapshot
            facility_type = RNG.choice(["Manufacturing", "Processing", "Warehouse"])
            cur.execute(
                "INSERT INTO facilities(region_id, facility_code, built_year, facility_type) VALUES (?,?,?,?);",
                (region_ids[region_name], code, built_year, facility_type),
            )
            fac_id = cur.lastrowid
            # Only add ownership rows for 2018-19
            for year in (2018, 2019):
                own = RNG.choice(["Owned", "Leased"])
                cur.execute(
                    "INSERT INTO ownership_status(facility_id, year, ownership) VALUES (?,?,?);",
                    (fac_id, year, own),
                )

    conn.commit()


def _populate_legal_cases(conn: sqlite3.Connection, region_ids: Dict[str, int]):
    """Insert some random legal cases as a red herring."""
    cur = conn.cursor()
    statuses = ["Open", "Settled", "Dismissed"]
    for _ in range(30):
        region_id = RNG.choice(list(region_ids.values()))
        opened_year = RNG.choice(range(2010, 2020))
        opened_on = f"{opened_year}-01-15"
        resolved_on = None if RNG.random() < 0.4 else f"{opened_year + RNG.randint(0,3)}-06-30"
        status = RNG.choice(statuses)
        cur.execute(
            "INSERT INTO legal_cases(region_id, opened_on, resolved_on, status) VALUES (?,?,?,?);",
            (region_id, opened_on, resolved_on, status),
        )
    conn.commit()

###############################################################################
# Main entry-point
###############################################################################

def parse_args():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        "--db_path",
        dest="db_path",
        default="synthetic_finance.db",
        help="Target path for the SQLite database (will be overwritten if exists).",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    conn = recreate_database(args.db_path)
    try:
        generate_schema(conn)
        region_ids = _insert_regions(conn)
        _populate_facilities(conn, region_ids)
        _populate_legal_cases(conn, region_ids)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
