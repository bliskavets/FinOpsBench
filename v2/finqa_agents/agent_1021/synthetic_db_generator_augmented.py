import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Synthetic Database Generator – *Augmented Version*
--------------------------------------------------
This script **re-creates** the database produced in the “plain” setup but with a
normalised (and more complex) schema as well as several distracting tables / rows
that are not required for answering the target question.

IMPORTANT:
The plain generator (step-2) already produced a file called `synthetic_finance.db`
with a *different* schema.  Re-using that file without wiping it would cause
column-mismatch errors (see the traceback in the previous step).  Therefore we
first DELETE any existing file at the chosen path before creating the new schema.
"""

# --------------------------------------------------------------------------------------
#  Core data reflecting the real disclosure numbers (needed for the final answer)
# --------------------------------------------------------------------------------------
CORE_DIVISIONS: List[Tuple[str]] = [
    ("mainline operations",),
    ("wholly-owned regional carriers",),
]

CORE_CATEGORIES: List[Tuple[str, int]] = [
    ("pilots and flight crew training instructors", 1),
    ("flight attendants", 1),
    ("maintenance personnel", 1),
    ("fleet service personnel", 1),
    ("passenger service personnel", 1),  # <—— category of interest
    ("administrative and other", 1),
]

# Rows correspond to categories, columns to divisions (in the same order as above)
HEADCOUNT_MATRIX: List[Tuple[int, int]] = [
    (13100, 3200),   # pilots …
    (24100, 1900),   # flight attendants
    (14400, 1800),   # maintenance personnel
    (16100, 3200),   # fleet service personnel
    (16500, 7100),   # passenger service personnel  ← target
    (14700, 2400),   # administrative & other
]

# --------------------------------------------------------------------------------------
#  Extra “noise” data – does NOT count toward official totals
# --------------------------------------------------------------------------------------
NOISE_CATEGORIES: List[Tuple[str, int]] = [
    ("seasonal interns", 0),
    ("contractors", 0),
    ("retired staff on benefits", 0),
]

NOISE_HEADCOUNTS: List[Tuple[int, int]] = [
    (300, 50),
    (500, 120),
    (0, 0),
]


# ======================================================================================
#  Schema helpers
# ======================================================================================

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* === Core normalised tables === */
        CREATE TABLE divisions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE categories (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            name              TEXT UNIQUE NOT NULL,
            include_in_totals INTEGER NOT NULL CHECK(include_in_totals IN (0,1))
        );

        CREATE TABLE employee_counts (
            category_id INTEGER NOT NULL,
            division_id INTEGER NOT NULL,
            headcount   INTEGER NOT NULL,
            PRIMARY KEY (category_id, division_id),
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            FOREIGN KEY (division_id) REFERENCES divisions(id) ON DELETE CASCADE
        );

        /* === Completely irrelevant distraction table === */
        CREATE TABLE aircraft_fleet (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            aircraft_type TEXT NOT NULL,
            units         INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # --------------------------------------------------
    # Divisions
    # --------------------------------------------------
    cur.executemany("INSERT INTO divisions(name) VALUES (?)", CORE_DIVISIONS)
    cur.execute("SELECT id, name FROM divisions")
    division_map = {name: did for did, name in cur.fetchall()}

    # --------------------------------------------------
    # Categories (core + noise)
    # --------------------------------------------------
    cur.executemany("INSERT INTO categories(name, include_in_totals) VALUES (?, ?)", CORE_CATEGORIES)
    cur.executemany("INSERT INTO categories(name, include_in_totals) VALUES (?, ?)", NOISE_CATEGORIES)
    cur.execute("SELECT id, name FROM categories")
    category_map = {name: cid for cid, name in cur.fetchall()}

    # --------------------------------------------------
    # Head-count data – core categories
    # --------------------------------------------------
    for cat_idx, counts in enumerate(HEADCOUNT_MATRIX):
        cat_name = CORE_CATEGORIES[cat_idx][0]
        for div_idx, count in enumerate(counts):
            div_name = CORE_DIVISIONS[div_idx][0]
            cur.execute(
                "INSERT INTO employee_counts(category_id, division_id, headcount) VALUES (?,?,?)",
                (category_map[cat_name], division_map[div_name], count),
            )

    # --------------------------------------------------
    # Head-count data – noise categories
    # --------------------------------------------------
    for noise_idx, counts in enumerate(NOISE_HEADCOUNTS):
        cat_name = NOISE_CATEGORIES[noise_idx][0]
        for div_idx, count in enumerate(counts):
            div_name = CORE_DIVISIONS[div_idx][0]
            cur.execute(
                "INSERT INTO employee_counts(category_id, division_id, headcount) VALUES (?,?,?)",
                (category_map[cat_name], division_map[div_name], count),
            )

    # --------------------------------------------------
    # Irrelevant aircraft fleet data
    # --------------------------------------------------
    fleet_rows = [
        ("Boeing 737", 320),
        ("Airbus A320", 210),
        ("Embraer E175", 75),
    ]
    cur.executemany("INSERT INTO aircraft_fleet(aircraft_type, units) VALUES (?, ?)", fleet_rows)

    conn.commit()


# ======================================================================================
#  Main entry-point
# ======================================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the *augmented* airline employment database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite DB to create / overwrite (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # If a previous (incompatible) DB exists at this path, wipe it first so that
    # the new, normalised schema can be created without conflicts.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
