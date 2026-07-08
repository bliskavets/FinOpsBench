import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a **richer** SQLite database than the one created in
`synthetic_db_generator.py`.  The goal is to force an agent to perform
multi-hop reasoning by spreading the relevant information across multiple
linked tables and by seeding a fair amount of distracting (irrelevant)
records.

Schema overview
===============
1. acquisitions
   -------------
   id                   INTEGER  PRIMARY KEY
   target               TEXT     -- the company being acquired
   announcement_date    TEXT     -- ISO-8601 date string
   total_purchase_price REAL

2. component_categories
   ---------------------
   id            INTEGER  PRIMARY KEY
   category_name TEXT     UNIQUE

3. acquisition_components
   -----------------------
   id             INTEGER  PRIMARY KEY
   acquisition_id INTEGER  REFERENCES acquisitions(id)
   category_id    INTEGER  REFERENCES component_categories(id)
   component_name TEXT
   amount         REAL     -- dollar value (liabilities can be negative)

*Motivation*:  To compute the percentage of goodwill that makes up the
purchase price for one particular acquisition ("Greenline Financial
Technologies") an agent now has to:  (1) locate the acquisition row,
(2) join with acquisition_components to fetch the goodwill amount,
(3) read the purchase price stored in the parent table, and finally
(4) perform the arithmetic.  Additional acquisitions and many component
rows are inserted so that naive selection strategies are error-prone.
"""

# ---------------------------------------------------------------------------
# Hard-coded, **deterministic** synthetic data so that test results are stable
# ---------------------------------------------------------------------------

ACQUISITIONS: List[Tuple[int, str, str, float]] = [
    # id, target, announcement_date, total_purchase_price
    (1, "Greenline Financial Technologies", "2008-03-05", 42418.0),
    (2, "Fictitious Analytics LLC",              "2010-07-14", 58000.0),
    (3, "QuantEdge AI Inc.",                     "2012-11-30", 123000.0),
]

# component data keyed by acquisition_id so that we can loop programmatically
COMPONENTS: Dict[int, List[Tuple[str, str, float]]] = {
    1: [  # Greenline (this is the ONLY acquisition relevant for the question)
        ("cash", "assets", 6406.0),
        ("accounts receivable", "assets", 2139.0),
        ("amortizable intangibles", "intangibles", 8330.0),
        ("goodwill", "goodwill", 29405.0),
        ("deferred tax assets net", "assets", 3410.0),
        (
            "other assets including investment in tradehelm",
            "assets",
            1429.0,
        ),
        (
            "accounts payable accrued expenses and deferred revenue",
            "liabilities",
            -8701.0,
        ),
    ],
    2: [  # Distractor acquisition #1 – completely irrelevant numbers
        ("cash", "assets", 11000.0),
        ("goodwill", "goodwill", 12000.0),
        ("customer relationships", "intangibles", 8000.0),
        ("trade payables", "liabilities", -6000.0),
    ],
    3: [  # Distractor acquisition #2 – even bigger numbers
        ("cash", "assets", 25000.0),
        ("goodwill", "goodwill", 45000.0),
        ("developed software", "intangibles", 22000.0),
        ("deferred revenue", "liabilities", -14000.0),
    ],
}

CATEGORY_NAMES = [
    "assets",
    "liabilities",
    "goodwill",      # keep goodwill its own category – helps showcase JOIN logic
    "intangibles",
]

# ---------------------------------
# Database-building helper functions
# ---------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS acquisition_components;
        DROP TABLE IF EXISTS component_categories;
        DROP TABLE IF EXISTS acquisitions;

        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            target TEXT NOT NULL,
            announcement_date TEXT,
            total_purchase_price REAL NOT NULL
        );

        CREATE TABLE component_categories (
            id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE acquisition_components (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            component_name TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY(category_id)    REFERENCES component_categories(id)
        );
        """
    )
    conn.commit()


def _populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO component_categories (category_name) VALUES (?);",
        [(name,) for name in CATEGORY_NAMES],
    )
    conn.commit()


def _category_id_lookup(conn: sqlite3.Connection) -> Dict[str, int]:
    cur = conn.cursor()
    cur.execute("SELECT id, category_name FROM component_categories;")
    return {name: cid for cid, name in cur.fetchall()}


def _populate_acquisitions(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO acquisitions (id, target, announcement_date, total_purchase_price)\n         VALUES (?, ?, ?, ?);",
        ACQUISITIONS,
    )
    conn.commit()


def _populate_components(conn: sqlite3.Connection):
    category_map = _category_id_lookup(conn)
    cur = conn.cursor()

    rows_to_insert: List[Tuple[int, int, str, float]] = []
    for acq_id, component_rows in COMPONENTS.items():
        for comp_name, cat_name, amount in component_rows:
            cat_id = category_map[cat_name]
            rows_to_insert.append((acq_id, cat_id, comp_name, amount))

    cur.executemany(
        """
        INSERT INTO acquisition_components (acquisition_id, category_id, component_name, amount)
        VALUES (?, ?, ?, ?);
        """,
        rows_to_insert,
    )
    conn.commit()


# ---------------
# Public  entry
# ---------------

def build_augmented_database(db_path: Path):
    """Create the augmented SQLite DB at the specified file path."""

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        _create_schema(conn)
        _populate_reference_tables(conn)
        _populate_acquisitions(conn)
        _populate_components(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Location where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(Path(args.output))


if __name__ == "__main__":
    main()
