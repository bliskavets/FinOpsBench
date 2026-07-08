import argparse
import sqlite3
import random
from typing import Dict, List

""" synthetic_db_generator_augmented.py
This script creates a richer / more distracting SQLite database for the Alumina
sales scenario.  The schema is intentionally more normalized and contains extra
noise rows so that an agent must locate the right category/segment/year before
it can compute the desired percentage reduction.

Schema (simplified):

    categories(id INTEGER PK, name TEXT UNIQUE)
    segments(id INTEGER PK, name TEXT UNIQUE)   -- e.g. only "Alumina" for now
    years(year INTEGER PK)                      -- convenience dimension table
    sales(
        id          INTEGER PK,
        year        INTEGER REFERENCES years(year),
        segment_id  INTEGER REFERENCES segments(id),
        category_id INTEGER REFERENCES categories(id),
        amount      REAL
    )

Only a subset of rows is actually useful (the ones where category is
"intersegment sales" or "total sales" *and* segment is "Alumina").  Everything
else is filler to increase the search space.
"""

# ---------------------------------------------------------------------------
# Canonical data that is *truly* relevant to the downstream question.
# ---------------------------------------------------------------------------
CORE_DATA: Dict[str, Dict[int, float]] = {
    "intersegment sales": {
        2015: 1687,
        2014: 1941,
        2013: 2235,
    },
    "total sales": {
        2015: 5142,
        2014: 5450,
        2013: 5561,
    },
}

SEGMENT_NAME = "Alumina"

# Extra categories and dummy numbers that are *not* required to solve the task
DISTRACTOR_CATEGORIES = [
    "third-party sales",
    "other revenue",
    "maintenance cost",
    "marketing spend",
    "research grants",
]

# Years we will populate for distractors — includes valid and out-of-scope ones
ALL_YEARS: List[int] = [2012, 2013, 2014, 2015, 2016]


# ---------------------------------------------------------------------------
# Database builder helpers
# ---------------------------------------------------------------------------

def create_tables(cur):
    """Create all tables (drop if they already exist to keep script idempotent)."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS sales;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS segments;
        
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE sales (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL REFERENCES years(year),
            segment_id  INTEGER NOT NULL REFERENCES segments(id),
            category_id INTEGER NOT NULL REFERENCES categories(id),
            amount      REAL NOT NULL
        );
        """
    )


def seed_dimension_tables(cur):
    """Insert rows into dimension tables and return mapping dicts for FK use."""
    # segments
    cur.execute("INSERT INTO segments(name) VALUES (?)", (SEGMENT_NAME,))
    segment_id = cur.lastrowid

    # years – all years 2012-2016 inclusive (helps add more potential rows)
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in ALL_YEARS])

    # categories – core + distractors
    category_map = {}
    for cat in list(CORE_DATA.keys()) + DISTRACTOR_CATEGORIES:
        cur.execute("INSERT INTO categories(name) VALUES (?)", (cat,))
        category_map[cat] = cur.lastrowid

    return segment_id, category_map


def seed_core_sales(cur, segment_id: int, category_map: Dict[str, int]):
    """Insert the ground-truth sales figures for the relevant categories."""
    rows = []
    for category, yearly_values in CORE_DATA.items():
        cat_id = category_map[category]
        for year, amount in yearly_values.items():
            rows.append((year, segment_id, cat_id, amount))
    cur.executemany(
        "INSERT INTO sales(year, segment_id, category_id, amount) VALUES (?,?,?,?)",
        rows,
    )


def seed_distractor_sales(cur, segment_id: int, category_map: Dict[str, int]):
    """Insert randomly-generated distractor rows that are not relevant."""
    rng = random.Random(42)  # deterministic noise
    rows = []
    for cat in DISTRACTOR_CATEGORIES:
        cat_id = category_map[cat]
        for year in ALL_YEARS:
            # Make sure we *don’t* accidentally overwrite real data if same (cat,year)
            if cat in CORE_DATA and year in CORE_DATA[cat]:
                continue
            # Generate a pseudo-realistic random number in the 1000-6000 range
            amount = rng.randint(1000, 6000)
            rows.append((year, segment_id, cat_id, amount))

    # Add a *second* segment called "Aerospace" to further increase confusion
    cur.execute("INSERT INTO segments(name) VALUES (?)", ("Aerospace",))
    aerospace_id = cur.lastrowid
    # populate same categories with random values for aerospace segment
    for cat, cat_id in category_map.items():
        for year in ALL_YEARS:
            amount = rng.randint(800, 7000)
            rows.append((year, aerospace_id, cat_id, amount))

    cur.executemany(
        "INSERT INTO sales(year, segment_id, category_id, amount) VALUES (?,?,?,?)",
        rows,
    )


def create_db(path: str = "synthetic_finance.db"):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_tables(cur)
    segment_id, category_map = seed_dimension_tables(cur)

    seed_core_sales(cur, segment_id, category_map)
    seed_distractor_sales(cur, segment_id, category_map)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be saved",
    )
    args = parser.parse_args()
    create_db(args.output)
