import argparse
import os
import sqlite3
import random
from typing import List, Tuple

###############################################################################
# Synthetic (augmented) database generator
###############################################################################

"""
This augmented generator builds on top of the minimal database from step-2 but
introduces a richer schema and a considerably larger amount of data intended to
obfuscate the straightforward solution path.  

Key design choices for additional complexity:
1. A parent / subsidiary hierarchy for companies is introduced via a dedicated
   `companies` table with a self-referencing `parent_company_id` column.
   ‑ `Entergy Corporation` is the parent for all of the Entergy subsidiaries
     listed in the original disclosure.
   ‑ Several *unrelated* energy holding companies ("Acme Power", "Globex Energy"
     …) together with their own subsidiaries are also inserted to enlarge the
     search space.
2.  Employment numbers are now stored *per year* and *per employment type* in
    an `employment_counts` table.  Multiple years (2001-2006) are generated for
    every company, but only the 2004 figures for the Entergy subsidiaries match
    the real disclosure.  Other years & companies receive random, irrelevant
    values.
3.  The aggregated “total full-time” number is **not** stored explicitly.  It
    must be derived by summing the individual subsidiary rows – forcing an
    additional reasoning hop.
4.  Part-time employment rows as well as rows where `headcount` is NULL are
    added to distract naïve agents.
"""

###############################################################################
# Constants with the *true* 2004 figures we care about
###############################################################################

ENTERGY_2004_FULL_TIME_COUNTS = {
    "entergy arkansas": 1494,
    "entergy gulf states": 1641,
    "entergy louisiana": 943,
    "entergy mississippi": 793,
    "entergy new orleans": 403,
    "system energy": None,  # originally “-” in the filing
    "entergy operations": 2735,
    "entergy services": 2704,
    "entergy nuclear operations": 3245,
    "other subsidiaries": 277,
}

YEARS: List[int] = list(range(2001, 2007))  # 2001-2006 inclusive
EMPLOYMENT_TYPES: List[str] = ["full_time", "part_time"]

###############################################################################
# Helper functions
###############################################################################

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables used in the augmented schema."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS employment_counts;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            company_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name               TEXT UNIQUE NOT NULL,
            parent_company_id  INTEGER REFERENCES companies (company_id)
        );

        CREATE TABLE employment_counts (
            company_id        INTEGER NOT NULL REFERENCES companies (company_id),
            year              INTEGER NOT NULL,
            employment_type   TEXT    NOT NULL,               -- 'full_time' | 'part_time'
            headcount         INTEGER,                        -- NULL = not reported / N/A
            UNIQUE (company_id, year, employment_type)        -- prevent duplicates
        );
        """
    )


def insert_company(cur: sqlite3.Cursor, name: str, parent_name: str | None) -> int:
    """Insert a company and return its ID (creates parent first if needed)."""
    # Ensure parent exists
    parent_id: int | None = None
    if parent_name is not None:
        cur.execute("SELECT company_id FROM companies WHERE name = ?", (parent_name,))
        row = cur.fetchone()
        if row is None:
            parent_id = insert_company(cur, parent_name, None)
        else:
            parent_id = row[0]

    # Try to insert this company
    cur.execute("SELECT company_id FROM companies WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute(
        "INSERT INTO companies (name, parent_company_id) VALUES (?, ?)",
        (name, parent_id),
    )
    return cur.lastrowid


def insert_employment_rows(
    cur: sqlite3.Cursor,
    company_id: int,
    full_time_by_year: dict[int, int | None],
    min_random: int = 80,
    max_random: int = 4000,
) -> None:
    """Insert both full-time and part-time rows for every year in YEARS."""
    for yr in YEARS:
        ft_val = full_time_by_year.get(yr)
        if ft_val is None:
            # Random, irrelevant number or NULL to create noise
            ft_val = random.choice([None, random.randint(min_random, max_random)])
        pt_val = random.choice([None, random.randint(20, 600)])
        for etype, val in (("full_time", ft_val), ("part_time", pt_val)):
            cur.execute(
                "INSERT OR IGNORE INTO employment_counts (company_id, year, employment_type, headcount) "
                "VALUES (?, ?, ?, ?)",
                (company_id, yr, etype, val),
            )

###############################################################################
# Main DB construction
###############################################################################

def build_database(db_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)

    # 1) Insert Entergy parent
    entergy_parent_id = insert_company(cur, "Entergy Corporation", None)

    # 2) Insert subsidiaries with true 2004 full-time counts
    for sub_name, true_2004_ft in ENTERGY_2004_FULL_TIME_COUNTS.items():
        cid = insert_company(cur, sub_name.title(), "Entergy Corporation")
        ft_map = {2004: true_2004_ft}
        insert_employment_rows(cur, cid, ft_map)

    # 3) Insert unrelated holding companies and their subsidiaries (noise)
    unrelated_groups: List[Tuple[str, List[str]]] = [
        ("Acme Power Corporation", ["Acme West", "Acme East", "Acme Renewables"]),
        ("Globex Energy", ["Globex Nuclear", "Globex Transmission"]),
        ("Initech Utilities", ["Initech Hydro", "Initech Solar"]),
    ]

    for parent, subs in unrelated_groups:
        pid = insert_company(cur, parent, None)
        # Give parent its own employment rows (random)
        insert_employment_rows(cur, pid, {})
        for sub in subs:
            cid = insert_company(cur, sub, parent)
            insert_employment_rows(cur, cid, {})

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path (file) where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    random.seed(42)  # determinism for reproducibility
    build_database(args.output)


if __name__ == "__main__":
    main()
