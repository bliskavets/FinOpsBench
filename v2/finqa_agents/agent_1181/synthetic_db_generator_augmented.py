import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator purposefully introduces a
richer, more granular schema (and plenty of distracting data) while still
retaining all the information required to compute the net three-year change
in AOCI for all derivatives and marketable securities.

Schema overview
===============
1. groups
   - group_code   TEXT  PRIMARY KEY
   - group_name   TEXT  Human-friendly description

2. components
   - component_code  TEXT  PRIMARY KEY
   - component_name  TEXT
   - group_code      TEXT  FOREIGN KEY → groups.group_code

3. aoci_values
   - year            INTEGER
   - component_code  TEXT       FOREIGN KEY → components.component_code
   - amount          INTEGER    (stored in **thousands** of USD)
   - PRIMARY KEY (year, component_code)

Additional (irrelevant) groups/components are inserted so that the database is
NOT trivially exploitable by an agent that merely sums *all* components.
Only the "DMS" (Derivatives & Marketable Securities) group is relevant.
"""

# ---------------------------------------------------------------------------
# Helper data (deterministic so that the same DB is produced every time)
# ---------------------------------------------------------------------------

GROUPS: List[Tuple[str, str]] = [
    ("DMS", "Derivatives and Marketable Securities"),
    ("FX", "Foreign Currency Translation Adjustments"),
    ("PEN", "Pension Related Adjustments"),
]

COMPONENTS: List[Tuple[str, str, str]] = [
    # Relevant components (belonging to DMS)
    ("DERIV1", "Net unrealized gain on derivative instruments (1)", "DMS"),
    ("DERIV2", "SL Green share of JV net unrealized gain on derivative instruments (2)", "DMS"),
    ("MKTSEC", "Net unrealized gain on marketable securities", "DMS"),

    # Noise components (belonging to other groups)
    ("FXTR", "Cumulative foreign currency translation", "FX"),
    ("PBO", "Projected benefit obligation adjustments", "PEN"),
]

# Precise numbers taken from the original report (TOTAL column equals the sum
# of DERIV1 + DERIV2 + MKTSEC for the given year).
PRECISION_DATA: Dict[int, Dict[str, int]] = {
    2014: {"DERIV1": -9498, "DERIV2": -95,   "MKTSEC": 2613},
    2015: {"DERIV1": -10160, "DERIV2": -592,  "MKTSEC": 2003},
    2016: {"DERIV1": 12596,  "DERIV2": 4021,  "MKTSEC": 5520},
    2017: {"DERIV1": 12542,  "DERIV2": 5020,  "MKTSEC": 1042},
}

# Years we want to seed (include extra years for distraction)
YEARS: List[int] = list(range(2012, 2020))  # 2012 … 2019 inclusive


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS groups (
            group_code TEXT PRIMARY KEY,
            group_name TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS components (
            component_code TEXT PRIMARY KEY,
            component_name TEXT NOT NULL,
            group_code TEXT NOT NULL,
            FOREIGN KEY (group_code) REFERENCES groups(group_code)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aoci_values (
            year INTEGER NOT NULL,
            component_code TEXT NOT NULL,
            amount INTEGER NOT NULL, -- stored in thousands USD
            PRIMARY KEY (year, component_code),
            FOREIGN KEY (component_code) REFERENCES components(component_code)
        )
        """
    )

    conn.commit()


def seed_groups_and_components(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO groups (group_code, group_name) VALUES (?, ?)", GROUPS)
    cur.executemany(
        "INSERT OR REPLACE INTO components (component_code, component_name, group_code) VALUES (?, ?, ?)",
        COMPONENTS,
    )
    conn.commit()


def deterministic_noise(year: int, component_code: str) -> int:
    """Return a pseudo-random *but deterministic* noise amount (in thousands)."""
    # Simple linear congruential idea so that values look random yet reproducible.
    seed_val = abs(hash((year, component_code))) % 10_000  # 0 … 9999
    sign = 1 if seed_val % 2 == 0 else -1
    return sign * (seed_val % 5000)  # between -4999 and +4999


def seed_aoci_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    records: List[Tuple[int, str, int]] = []
    for year in YEARS:
        for component_code, _, _ in COMPONENTS:
            if year in PRECISION_DATA and component_code in PRECISION_DATA[year]:
                amount = PRECISION_DATA[year][component_code]
            else:
                # Generate irrelevant but plausible-looking numbers
                amount = deterministic_noise(year, component_code)
            records.append((year, component_code, amount))

    cur.executemany(
        "INSERT OR REPLACE INTO aoci_values (year, component_code, amount) VALUES (?, ?, ?)",
        records,
    )
    conn.commit()


def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)  # ensure a clean start

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_groups_and_components(conn)
        seed_aoci_values(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for the AOCI task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to create.")
    args = parser.parse_args()

    build_database(args.output)
