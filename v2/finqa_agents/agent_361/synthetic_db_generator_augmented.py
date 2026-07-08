import argparse
import os
import sqlite3
from random import randint, seed

"""
synthetic_db_generator_augmented.py
---------------------------------------------------------------------
This script creates a *richer* SQLite database than the minimal one
used in the first stages.  The goal is to keep the core information
needed for answering the target question while surrounding it with
plausible but irrelevant tables/rows that may distract a naïve agent.

Schema overview (foreign-key arrows point *to* the referenced table):

    obligation_types  <────  commitments  ────>  years
            ↑                            ↑
            └──────  group_mapping  ─────┘        
                        ↑
                obligation_groups

Tables
------
1. obligation_types(id, name)
   A catalogue of every obligation label.

2. years(id, label)
   A catalogue of calendar years (2010-2025).

3. commitments(obligation_type_id, year_id, amount_millions)
   The numeric values (in millions USD).

4. obligation_groups(id, group_name)
   Higher-level buckets (e.g. “operating”, “financial”).

5. group_mapping(obligation_type_id, group_id)
   Many-to-one mapping so that an obligation type belongs to one group.

Extra noise
-----------
•  Additional obligation types ("maintenance contracts", "interest
   payments" …) with realistic-looking but *irrelevant* numbers.
•  Years beyond the disclosure horizon (up to 2025).
•  Random amounts for all extra rows to increase search space.

Despite the clutter, the lease-obligation and total-commitment figures
for 2015 (142 and 3408) are faithfully preserved so that the correct
answer (4 %) remains obtainable via joins.
---------------------------------------------------------------------
"""

# Hard-coded seed so that the random noise is deterministic and the
# database is reproducible across runs.
seed(42)

# ------------------------------------------------------------------
# Core data (needed to answer the question)
# ------------------------------------------------------------------
CORE_DATA = [
    ("lease obligations", 2015, 142),
    ("lease obligations", 2016, 106),
    ("lease obligations", 2017, 84),
    ("lease obligations", 2018, 63),
    ("lease obligations", 2019, 45),
    ("lease obligations", 2020, 91),  # "thereafter" bucket mapped to 2020

    ("purchase obligations", 2015, 3266),
    ("purchase obligations", 2016, 761),
    ("purchase obligations", 2017, 583),
    ("purchase obligations", 2018, 463),
    ("purchase obligations", 2019, 422),
    ("purchase obligations", 2020, 1690),

    ("total", 2015, 3408),
    ("total", 2016, 867),
    ("total", 2017, 667),
    ("total", 2018, 526),
    ("total", 2019, 467),
    ("total", 2020, 1781),
]

# ------------------------------------------------------------------
# Distraction data (NOT necessary to answer the question but makes the
# environment richer and search space larger)
# ------------------------------------------------------------------
EXTRA_OBLIGATION_TYPES = [
    "maintenance contracts",
    "interest payments",
    "service level agreements",
    "future R&D spend commitments",
    "fuel hedging contracts",
]

EXTRA_YEARS = list(range(2010, 2026))


def _generate_extra_rows():
    """Return a list of tuples (obligation_type, year, amount_millions)."""
    extra_rows = []
    for obl in EXTRA_OBLIGATION_TYPES:
        for yr in EXTRA_YEARS:
            # Skip years that already exist for core types – unnecessary but
            # keeps the dataset tidy.
            amount = randint(20, 5000)  # plausible but random
            extra_rows.append((obl, yr, amount))
    return extra_rows


# Merge the two data sets
ALL_DATA = CORE_DATA + _generate_extra_rows()

# Obligation groups mapping (another layer of indirection)
GROUPS = {
    "operating": [
        "lease obligations",
        "service level agreements",
        "maintenance contracts",
    ],
    "financial": [
        "interest payments",
        "fuel hedging contracts",
    ],
    "strategic": [
        "future R&D spend commitments",
        "purchase obligations",
        "total",  # treat the aggregate as its own group member
    ],
}


# ------------------------------------------------------------------
# Database creation logic
# ------------------------------------------------------------------

def create_database(path: str):
    """(Re)create the SQLite database at *path* with the augmented schema."""
    # Ensure a clean slate
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign keys for referential integrity
    cur.execute("PRAGMA foreign_keys = ON;")

    # 1. Catalogue tables
    cur.execute(
        """
        CREATE TABLE obligation_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            label INTEGER UNIQUE NOT NULL
        );
        """
    )

    # 2. Core fact table
    cur.execute(
        """
        CREATE TABLE commitments (
            obligation_type_id INTEGER NOT NULL,
            year_id            INTEGER NOT NULL,
            amount_millions    INTEGER NOT NULL,
            PRIMARY KEY (obligation_type_id, year_id),
            FOREIGN KEY (obligation_type_id) REFERENCES obligation_types(id),
            FOREIGN KEY (year_id)            REFERENCES years(id)
        );
        """
    )

    # 3. Higher-level grouping noise
    cur.execute(
        """
        CREATE TABLE obligation_groups (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            group_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE group_mapping (
            obligation_type_id INTEGER PRIMARY KEY,
            group_id          INTEGER NOT NULL,
            FOREIGN KEY (obligation_type_id) REFERENCES obligation_types(id),
            FOREIGN KEY (group_id)          REFERENCES obligation_groups(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables (obligation_types, years, obligation_groups)
    # ------------------------------------------------------------------
    obligation_types = sorted({row[0] for row in ALL_DATA})
    years = sorted({row[1] for row in ALL_DATA})

    cur.executemany("INSERT INTO obligation_types(name) VALUES (?);", [(n,) for n in obligation_types])
    cur.executemany("INSERT INTO years(label)      VALUES (?);", [(y,) for y in years])

    # Insert obligation groups
    cur.executemany("INSERT INTO obligation_groups(group_name) VALUES (?);", [(g,) for g in GROUPS.keys()])

    # Build quick-lookup dicts so we do not query inside tight loops
    cur.execute("SELECT id, name FROM obligation_types;")
    obl_lookup = {name: oid for oid, name in cur.fetchall()}

    cur.execute("SELECT id, label FROM years;")
    year_lookup = {label: yid for yid, label in cur.fetchall()}

    cur.execute("SELECT id, group_name FROM obligation_groups;")
    group_lookup = {gname: gid for gid, gname in cur.fetchall()}

    # Map obligation types to groups (only if defined in GROUPS)
    mapping_rows = []
    for grp_name, members in GROUPS.items():
        for m in members:
            oid = obl_lookup[m]
            gid = group_lookup[grp_name]
            mapping_rows.append((oid, gid))
    cur.executemany("INSERT INTO group_mapping(obligation_type_id, group_id) VALUES (?, ?);", mapping_rows)

    # ------------------------------------------------------------------
    # Populate fact table (commitments)
    # ------------------------------------------------------------------
    commit_rows = [
        (obl_lookup[obl], year_lookup[yr], amt) for obl, yr, amt in ALL_DATA
    ]
    cur.executemany(
        "INSERT INTO commitments(obligation_type_id, year_id, amount_millions) VALUES (?, ?, ?);",
        commit_rows,
    )

    conn.commit()
    conn.close()


# ------------------------------------------------------------------
# CLI entry-point
# ------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
