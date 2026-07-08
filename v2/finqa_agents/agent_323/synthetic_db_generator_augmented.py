import argparse
import os
import sqlite3
from typing import List, Tuple

###########################################################
# Synthetic DB Generator – Augmented (hard-mode) version  #
###########################################################
# The goal of this augmented generator is to create a more
# realistic – and therefore noisier – schema.  The answer
# to the target question is still reachable, but only via
# the intended relational path (region → id → acreage).
###########################################################

# ---------------------------------------------------------------------------
# Core data taken from the disclosure (values are expressed in *thousands*).
# ---------------------------------------------------------------------------
CORE_DATA: List[Tuple[str, int, int]] = [
    ("u.s.", 2015, 211),
    ("u.s.", 2016, 150),
    ("u.s.", 2017, 94),
    ("e.g.", 2015, 36),        # Equatorial Guinea abbrev.
    ("e.g.", 2016, 2014),
    ("e.g.", 2017, 2014),
    ("other africa", 2015, 1950),
    ("other africa", 2016, 1502),
    ("other africa", 2017, 1089),
    ("total africa", 2015, 1986),
    ("total africa", 2016, 1502),
    ("total africa", 2017, 1089),
    ("other international", 2015, 88),
    ("other international", 2016, 2014),
    ("other international", 2017, 2014),
    ("total", 2015, 2285),
    ("total", 2016, 1652),
    ("total", 2017, 1183),
]

# ---------------------------------------------------------------------------
# Additional noise – regions / years that are *irrelevant* to the target Q.
# ---------------------------------------------------------------------------
DECOY_DATA: List[Tuple[str, int, int]] = [
    ("canada", 2015, 123),
    ("europe", 2015, 456),
    ("asia", 2015, 789),
    ("u.s.", 2018, 85),
    ("total", 2018, 2500),
]

ALL_DATA = CORE_DATA + DECOY_DATA

# ---------------------------------------------------------------------------
# Region meta information & aliases – forces a 2-hop resolution (name ➜ id).
# ---------------------------------------------------------------------------
REGION_ALIASES = {
    "u.s.": ["us", "u.s", "united states", "usa"],
    "e.g.": ["equatorial guinea", "e.g", "eg"],
    "other africa": [],
    "total africa": [],
    "other international": [],
    "total": ["company total", "overall"],
    "canada": ["ca", "can"],
    "europe": ["eu", "european union"],
    "asia": [],
}

###########################################################
# Helper functions                                         
###########################################################

def create_schema(cur: sqlite3.Cursor) -> None:
    """Creates the augmented schema: regions, aliases, acres."""
    cur.executescript(
        """
        CREATE TABLE regions (
            region_id INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT NOT NULL UNIQUE,
            region_group  TEXT  -- optional grouping / continent
        );

        CREATE TABLE region_aliases (
            alias TEXT PRIMARY KEY,
            region_id INTEGER NOT NULL,
            FOREIGN KEY(region_id) REFERENCES regions(region_id)
        );

        CREATE TABLE undeveloped_acres (
            entry_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id      INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            acres_thousands INTEGER NOT NULL,
            UNIQUE (region_id, year),
            FOREIGN KEY(region_id) REFERENCES regions(region_id)
        );
        """
    )


def populate_regions_and_aliases(cur: sqlite3.Cursor) -> None:
    """Insert regions and their aliases into the DB."""
    for canonical_name, aliases in REGION_ALIASES.items():
        cur.execute(
            "INSERT INTO regions (canonical_name, region_group) VALUES (?, ?);",
            (canonical_name, None),
        )
        region_id = cur.lastrowid
        # Insert canonical name as its own alias for convenience
        cur.execute(
            "INSERT INTO region_aliases (alias, region_id) VALUES (?, ?);",
            (canonical_name.lower(), region_id),
        )
        # Insert provided aliases
        for a in aliases:
            cur.execute(
                "INSERT INTO region_aliases (alias, region_id) VALUES (?, ?);",
                (a.lower(), region_id),
            )


def populate_acreage(cur: sqlite3.Cursor) -> None:
    """Insert acreage rows."""
    # Build a mapping from name -> id first
    cur.execute("SELECT region_id, canonical_name FROM regions;")
    name_to_id = {row[1]: row[0] for row in cur.fetchall()}

    for name, year, acres in ALL_DATA:
        region_id = name_to_id.get(name)
        if region_id is None:
            # Should not happen, but skip silently to keep generator robust
            continue
        cur.execute(
            """
            INSERT INTO undeveloped_acres (region_id, year, acres_thousands)
            VALUES (?, ?, ?)
            ON CONFLICT(region_id, year) DO UPDATE SET acres_thousands=excluded.acres_thousands;
            """,
            (region_id, year, acres),
        )


def create_db(db_path: str) -> None:
    """Creates / overwrites the SQLite DB at *db_path*."""
    # Ensure fresh start
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_regions_and_aliases(cur)
    populate_acreage(cur)

    conn.commit()
    conn.close()


###########################################################
# Entry-point                                              
###########################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic database written to: {args.output}")


if __name__ == "__main__":
    main()
