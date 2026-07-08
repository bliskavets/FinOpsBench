import argparse
import random
import sqlite3
from pathlib import Path

"""
This *augmented* database generator purposefully introduces a richer schema and
lots of unrelated (distractor) data so that an agent must follow a slightly
longer reasoning chain to recover the numbers it truly needs.

Schema overview
---------------
1. compensation_category
      id INTEGER  PK
      name TEXT   UNIQUE – e.g. "restricted stock", "stock options", ...

2. fiscal_year
      id INTEGER  PK
      year INTEGER UNIQUE – 2000 .. 2020 (only a subset used in seed rows)

3. expense_fact
      id INTEGER  PK
      category_id  FK → compensation_category.id
      fiscal_year_id FK → fiscal_year.id
      amount_thousands REAL NOT NULL

4. business_segment  (pure distractor)
      id INTEGER PK
      name TEXT UNIQUE

5. segment_expense_bridge  (pure distractor / not needed for answer)
      id INTEGER PK
      segment_id FK → business_segment.id
      expense_fact_id FK → expense_fact.id

The *only* rows required to answer the target question are the two
`expense_fact` rows for the "restricted stock" category in fiscal years 2004
and 2005.  Everything else is filler to increase exploration space.
"""

######################################################################
#  Helpers
######################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS compensation_category (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT    NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS fiscal_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS expense_fact (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL REFERENCES compensation_category(id),
            fiscal_year_id  INTEGER NOT NULL REFERENCES fiscal_year(id),
            amount_thousands REAL NOT NULL,
            UNIQUE(category_id, fiscal_year_id)
        );

        -- Distractor tables below ------------------------------------------------
        CREATE TABLE IF NOT EXISTS business_segment (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS segment_expense_bridge (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id      INTEGER NOT NULL REFERENCES business_segment(id),
            expense_fact_id INTEGER NOT NULL REFERENCES expense_fact(id),
            allocation_pct  REAL NOT NULL  -- how much of the expense is allocated to the segment
        );
        """
    )
    conn.commit()


def seed_reference_data(conn: sqlite3.Connection):
    """Insert categories, years and segments used by the rest of the seed."""

    categories = [
        "restricted stock",
        "stock options",
        "deferred compensation",
        "executive bonuses",
        "pension expense",
    ]
    years = list(range(2000, 2021))  # many, but we will use only a few
    segments = ["industrial", "packaging", "international", "consumer brands"]

    cur = conn.cursor()

    cur.executemany(
        "INSERT OR IGNORE INTO compensation_category(name) VALUES (?)",
        [(c,) for c in categories],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year(year) VALUES (?)",
        [(y,) for y in years],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO business_segment(name) VALUES (?)",
        [(s,) for s in segments],
    )
    conn.commit()


def _category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM compensation_category WHERE name=?", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category {name!r} not found in DB (did seeding run?)")
    return row[0]


def _year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM fiscal_year WHERE year=?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} missing in DB (did seeding run?)")
    return row[0]


def populate_expense_facts(conn: sqlite3.Connection):
    """Insert both relevant and irrelevant rows into *expense_fact*."""

    cur = conn.cursor()

    # Relevant rows (answer depends on these)
    restricted_id = _category_id(conn, "restricted stock")
    for yr, amt in [(2004, 663), (2005, 1677), (2006, 2789)]:
        cur.execute(
            """
            INSERT OR IGNORE INTO expense_fact(category_id, fiscal_year_id, amount_thousands)
            VALUES (?, ?, ?)
            """,
            (restricted_id, _year_id(conn, yr), amt),
        )

    # Add lots of distractor rows for other categories and years (random numbers)
    random.seed(42)
    other_categories = [
        "stock options",
        "deferred compensation",
        "executive bonuses",
        "pension expense",
    ]
    for cat in other_categories:
        cat_id = _category_id(conn, cat)
        for yr in range(2002, 2010):
            amt = random.randint(500, 5000)
            cur.execute(
                "INSERT OR IGNORE INTO expense_fact(category_id, fiscal_year_id, amount_thousands) VALUES (?, ?, ?)",
                (cat_id, _year_id(conn, yr), amt),
            )

    conn.commit()


def populate_segment_bridge(conn: sqlite3.Connection):
    """Fill *segment_expense_bridge* purely as noise for the agent."""

    cur = conn.cursor()

    # Get all expense_fact IDs
    exp_ids = [row[0] for row in cur.execute("SELECT id FROM expense_fact").fetchall()]
    seg_ids = [row[0] for row in cur.execute("SELECT id FROM business_segment").fetchall()]

    # Create arbitrary allocations (each expense linked to 1-2 segments)
    random.seed(123)
    for exp_id in exp_ids:
        chosen_segments = random.sample(seg_ids, k=random.randint(1, 2))
        alloc_remaining = 1.0
        for i, seg_id in enumerate(chosen_segments):
            alloc = round(
                alloc_remaining if i == len(chosen_segments) - 1 else random.uniform(0.1, alloc_remaining),
                2,
            )
            alloc_remaining -= alloc
            cur.execute(
                "INSERT INTO segment_expense_bridge(segment_id, expense_fact_id, allocation_pct) VALUES (?, ?, ?)",
                (seg_id, exp_id, alloc),
            )
    conn.commit()


def build_database(db_path: Path):
    # Make sure the directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        seed_reference_data(conn)
        populate_expense_facts(conn)
        populate_segment_bridge(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
