import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer, *decoy-laden* SQLite database that still contains the
information necessary to compute the percentage decrease for the category
"aircraft and facility financing renegotiations and rejections" between the
fiscal years 2012 and 2013, but buries that information inside a more complex
schema with additional (misleading) data.

Schema (augmented version)
==========================
1.   years
       id        INTEGER  PRIMARY KEY
       year      INTEGER  -- e.g. 2013

2.   categories
       id        INTEGER  PRIMARY KEY
       name      TEXT UNIQUE  -- e.g. "pension and postretirement benefits"

3.   reorg_charges   (positive cost items)
       id            INTEGER  PRIMARY KEY
       category_id   INTEGER  REFERENCES categories(id)
       year_id       INTEGER  REFERENCES years(id)
       amount        REAL     -- POSITIVE number (in millions USD)

4.   reorg_credits   (offsets / credits)
       id            INTEGER  PRIMARY KEY
       category_id   INTEGER  REFERENCES categories(id)
       year_id       INTEGER  REFERENCES years(id)
       amount        REAL     -- POSITIVE number (in millions USD)

The *net* value for any (category, year) pair is defined as:
        net = charges.amount - credits.amount

Only ONE of the two tables is required to have a row for a given pair.  If a
pair is missing in either table, the missing component is assumed to be zero in
computations performed by the tools.

Data strategy
=============
 • All categories from the original snippet are inserted (plus a few decoys).
 • For the *target* category we split the original net amounts into separate
   charges/credits so that the agent must aggregate them to obtain the correct
   net figures:
       2013   charges = 700   credits = 380   (700-380 = 320)
       2012   charges = 2500  credits = 549   (2500-549 = 1951)
 • For all other categories we populate noisy values so that simple heuristics
   (e.g. picking the largest delta) mislead an un-careful agent.
"""

###############################################################################
# Configuration                                                               #
###############################################################################

CATEGORY_NAMES: List[str] = [
    "pension and postretirement benefits",
    "labor-related deemed claim",
    "aircraft and facility financing renegotiations and rejections",
    "fair value of conversion discount",
    "professional fees",
    "other",
    # extra decoys
    "stock-based compensation adjustments",
    "asset impairments and write-downs",
]

YEARS: List[int] = [2011, 2012, 2013, 2014]

# charges[(category, year)] = amount
CHARGES: Dict[Tuple[str, int], float] = {
    # --- target category (split across charges & credits) ---
    ("aircraft and facility financing renegotiations and rejections", 2013): 700.0,
    ("aircraft and facility financing renegotiations and rejections", 2012): 2500.0,

    # Various random-ish numbers for decoy categories (in millions)
    ("pension and postretirement benefits", 2013): 2100.0,
    ("pension and postretirement benefits", 2012): 50.0,
    ("labor-related deemed claim", 2013): 1900.0,
    ("labor-related deemed claim", 2012): 1950.0,
    ("fair value of conversion discount", 2013): 230.0,
    ("fair value of conversion discount", 2012): 210.0,
    ("professional fees", 2013): 220.0,
    ("professional fees", 2012): 250.0,
    ("other", 2013): 300.0,
    ("other", 2012): 100.0,
}

# credits[(category, year)] = amount  (positive number to be SUBTRACTED)
CREDITS: Dict[Tuple[str, int], float] = {
    # target category credits (so that net matches original)
    ("aircraft and facility financing renegotiations and rejections", 2013): 380.0,
    ("aircraft and facility financing renegotiations and rejections", 2012): 549.0,

    # small credits for other categories (noise)
    ("pension and postretirement benefits", 2013): 86.0,
    ("labor-related deemed claim", 2012): 0.0,
    ("other", 2013): 20.0,
}

###############################################################################
# Helper functions                                                            #
###############################################################################

def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reorg_charges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id),
            FOREIGN KEY(year_id)    REFERENCES years(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reorg_credits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id),
            FOREIGN KEY(year_id)    REFERENCES years(id)
        );
        """
    )
    conn.commit()


def _populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert years
    for yr in YEARS:
        cur.execute("INSERT INTO years (year) VALUES (?);", (yr,))

    # Insert categories
    for cat in CATEGORY_NAMES:
        cur.execute("INSERT INTO categories (name) VALUES (?);", (cat,))
    conn.commit()


def _id_for(cur: sqlite3.Cursor, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{value!r} not found in {table}.{column}")
    return row[0]


def _populate_amount_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper caches for FK lookups
    year_cache: Dict[int, int] = {}
    cat_cache: Dict[str, int] = {}

    def year_id(year_int: int) -> int:
        if year_int not in year_cache:
            year_cache[year_int] = _id_for(cur, "years", "year", year_int)
        return year_cache[year_int]

    def cat_id(name: str) -> int:
        if name not in cat_cache:
            cat_cache[name] = _id_for(cur, "categories", "name", name)
        return cat_cache[name]

    # Insert charges
    for (cat, yr), amt in CHARGES.items():
        cur.execute(
            "INSERT INTO reorg_charges (category_id, year_id, amount) VALUES (?,?,?);",
            (cat_id(cat), year_id(yr), amt),
        )

    # Insert credits (even 0 values from dict)
    for (cat, yr), amt in CREDITS.items():
        cur.execute(
            "INSERT INTO reorg_credits (category_id, year_id, amount) VALUES (?,?,?);",
            (cat_id(cat), year_id(yr), amt),
        )

    conn.commit()


def create_augmented_db(db_path: str):
    _remove_if_exists(db_path)
    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        _populate_reference_tables(conn)
        _populate_amount_tables(conn)
    finally:
        conn.close()

###############################################################################
# CLI                                                                        #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB successfully written to {args.output}")


if __name__ == "__main__":
    main()
