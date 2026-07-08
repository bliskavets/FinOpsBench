import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This script builds an AUGMENTED version of the synthetic_finance.db used in the
simpler environment.  The goal is to make the DB structure richer and therefore
harder for an agent to navigate **while keeping the ground-truth answer the
same**.

Schema (high-level)
-------------------
1. companies
   id INTEGER PK
   name TEXT NOT NULL UNIQUE          -- canonical company name (lower-case)
   parent_name TEXT                   -- e.g. "entergy corporation"
   sector TEXT                        -- e.g. "utility", "ipco", "merchant"

2. generating_units
   id INTEGER PK
   company_id INTEGER  FK -> companies(id)
   unit_name TEXT                     -- a friendly identifier (not unique)
   fuel_type TEXT                     -- gas/oil, nuclear, coal, hydro, solar…
   capacity_mw INTEGER               -- dependable load-carrying capability

The **totals** can be recovered by summing generating_units.capacity_mw for a
company.  Only seven companies have parent_name = "entergy corporation".  A
handful of extra companies that *do not* belong to Entergy are included as
"noise" so that a naïve agent might mistakenly use them.
"""

# -----------------------  Static source data  -----------------------

# Capacity break-down taken from the disclosure table in the scenario.  Each
# entry is (company_name, [(fuel_type, capacity_mw), ...])
_ENTERGY_CAPACITY: List[Tuple[str, List[Tuple[str, int]]]] = [
    (
        "entergy arkansas",
        [
            ("gas/oil", 1883),
            ("nuclear", 1839),
            ("coal", 1207),
            ("hydro", 70),
        ],
    ),
    (
        "entergy gulf states louisiana",
        [
            ("gas/oil", 2240),
            ("nuclear", 971),
            ("coal", 363),
        ],
    ),
    (
        "entergy louisiana",
        [
            ("gas/oil", 4685),
            ("nuclear", 1169),
        ],
    ),
    (
        "entergy mississippi",
        [
            ("gas/oil", 2804),
            ("coal", 420),
        ],
    ),
    (
        "entergy new orleans",
        [("gas/oil", 745)],
    ),
    (
        "entergy texas",
        [
            ("gas/oil", 2274),
            ("coal", 269),
        ],
    ),
    (
        "system energy",
        [("nuclear", 1139)],
    ),
]

# Some irrelevant utility companies to bloat the DB (noise).
_NOISE_COMPANIES: List[Tuple[str, List[Tuple[str, int]]]] = [
    (
        "duke energy florida",
        [
            ("gas/oil", 4500),
            ("solar", 300),
        ],
    ),
    (
        "nextera texas",
        [
            ("wind", 2500),
            ("solar", 700),
        ],
    ),
    (
        "exelon midwest",
        [
            ("nuclear", 3200),
            ("gas/oil", 600),
        ],
    ),
    (
        "southern california edison",
        [("solar", 1500), ("gas/oil", 1200)],
    ),
]

# -----------------------  Helper functions  -----------------------

def _remove_if_exists(path: str):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def _create_tables(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            parent_name TEXT,
            sector TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE generating_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            unit_name TEXT NOT NULL,
            fuel_type TEXT NOT NULL,
            capacity_mw INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )


def _insert_company(cur: sqlite3.Cursor, name: str, parent: str = None, sector: str = "utility") -> int:
    cur.execute(
        "INSERT INTO companies (name, parent_name, sector) VALUES (?, ?, ?);",
        (name, parent, sector),
    )
    return cur.lastrowid


def _insert_generating_unit(cur: sqlite3.Cursor, company_id: int, unit_name: str, fuel_type: str, capacity: int):
    cur.execute(
        """
        INSERT INTO generating_units (company_id, unit_name, fuel_type, capacity_mw)
        VALUES (?, ?, ?, ?);
        """,
        (company_id, unit_name, fuel_type, capacity),
    )


# -----------------------  Main builder  -----------------------

def build_augmented_db(db_path: str):
    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)

    # 1) Populate Entergy subsidiaries
    for comp_name, units in _ENTERGY_CAPACITY:
        cid = _insert_company(cur, comp_name, parent="entergy corporation", sector="utility")
        # Insert one row per *fuel type* (acts like an aggregated generation block)
        for fuel_type, capacity in units:
            unit_name = f"{comp_name.title()} {fuel_type.title()} Block"
            _insert_generating_unit(cur, cid, unit_name, fuel_type, capacity)

    # 2) Populate noise companies not belonging to Entergy
    for comp_name, units in _NOISE_COMPANIES:
        cid = _insert_company(cur, comp_name, parent=None, sector="utility")
        for fuel_type, capacity in units:
            unit_name = f"{comp_name.title()} {fuel_type.title()} Unit"
            _insert_generating_unit(cur, cid, unit_name, fuel_type, capacity)

    conn.commit()
    conn.close()


# -----------------------  CLI entry-point  -----------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with more complex schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()