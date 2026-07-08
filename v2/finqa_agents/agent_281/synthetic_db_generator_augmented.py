import argparse
import os
import sqlite3
from random import randint, uniform
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the minimal version.  The goal is to
introduce additional tables, extra rows and misleading information so that an
LLM-based agent has to plan multi-hop tool calls (and avoid a few traps) in
order to arrive at the correct answer.

Schema
======
1. acquisitions
   id                INTEGER  PK
   company_name      TEXT     UNIQUE NOT NULL
   acquisition_date  TEXT     ISO-8601 (YYYY-MM-DD)
   segment           TEXT     -- business segment into which the acquisition is reported
   purchase_price_mil REAL    -- total consideration (noise)

2. asset_categories
   id                INTEGER PK
   category_name     TEXT UNIQUE NOT NULL
   classification    TEXT NOT NULL   -- e.g. "tangible_non_current", "working_capital",
                                     --      "intangible", "goodwill", "financial", "other"

3. assets
   id                INTEGER PK
   acquisition_id    INTEGER NOT NULL  REFERENCES acquisitions(id)
   category_id       INTEGER NOT NULL  REFERENCES asset_categories(id)
   amount_mil        REAL NOT NULL     -- amount in millions USD (positive)

4. liabilities            ( *added only as a red-herring table* )
   id                INTEGER PK
   acquisition_id    INTEGER NOT NULL REFERENCES acquisitions(id)
   description       TEXT NOT NULL
   amount_mil        REAL NOT NULL     -- negative values typically

Only tables (1) through (3) are required for the correct calculation, but the
extra table plus the additional rows raise the complexity of the search space.
"""

# ---------------------------------------------------------------------------
#  Helper functions
# ---------------------------------------------------------------------------

def _rm_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL UNIQUE,
            acquisition_date TEXT NOT NULL,
            segment TEXT,
            purchase_price_mil REAL
        );

        CREATE TABLE asset_categories (
            id INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE,
            classification TEXT NOT NULL
        );

        CREATE TABLE assets (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_mil REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (category_id) REFERENCES asset_categories(id)
        );

        CREATE TABLE liabilities (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            amount_mil REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )


def _insert_asset_categories(cur: sqlite3.Cursor) -> None:
    """Populate the asset_categories table and keep IDs deterministic."""
    categories: List[Tuple[str, str]] = [
        ("cash and cash equivalents", "financial"),
        ("trade receivables", "working_capital"),
        ("inventories", "working_capital"),
        ("property, plant and equipment, net", "tangible_non_current"),
        ("intangible assets", "intangible"),
        ("goodwill", "goodwill"),
        ("other assets", "other"),
        # Extra categories to increase noise
        ("right-of-use assets", "tangible_non_current"),
        ("leasehold improvements", "tangible_non_current"),
        ("definite-lived intangible assets", "intangible"),
        ("cash surrender value of life insurance", "financial"),
    ]
    cur.executemany(
        "INSERT INTO asset_categories (category_name, classification) VALUES (?, ?);",
        categories,
    )


def _get_category_id(cur: sqlite3.Cursor, category_name: str) -> int:
    cur.execute("SELECT id FROM asset_categories WHERE category_name = ?", (category_name,))
    return cur.fetchone()[0]


def _insert_softer_acquisition(cur: sqlite3.Cursor):
    """Insert the So.f.ter S.p.A acquisition with the *true* numbers."""
    cur.execute(
        "INSERT INTO acquisitions (company_name, acquisition_date, segment, purchase_price_mil) "
        "VALUES (?, ?, ?, ?);",
        ("So.f.ter S.p.A.", "2016-12-01", "Advanced Engineered Materials", 189.0),
    )
    acq_id = cur.lastrowid

    # (category_name, amount_mil)
    assets = [
        ("cash and cash equivalents", 11),
        ("trade receivables", 53),
        ("inventories", 58),
        ("property, plant and equipment, net", 68),  # <- hard asset
        ("intangible assets", 79),
        ("goodwill", 106),
        ("other assets", 33),
    ]
    for cat_name, amt in assets:
        cat_id = _get_category_id(cur, cat_name)
        cur.execute(
            "INSERT INTO assets (acquisition_id, category_id, amount_mil) VALUES (?, ?, ?);",
            (acq_id, cat_id, amt),
        )

    # Add some liabilities for noise only
    cur.executemany(
        "INSERT INTO liabilities (acquisition_id, description, amount_mil) VALUES (?, ?, ?);",
        [
            (acq_id, "trade payables", -41),
            (acq_id, "total debt", -103),
            (acq_id, "deferred income taxes", -30),
            (acq_id, "other liabilities", -45),
        ],
    )


def _insert_dummy_acquisitions(cur: sqlite3.Cursor):
    """Create a handful of extra acquisitions with noisy/randomised numbers."""
    dummy_specs = [
        ("PolyComp Ltd", "2017-05-12", "Specialty Polymers"),
        ("NanoResin Corp", "2018-11-03", "Coatings & Adhesives"),
        ("MegaBlend Inc", "2015-02-20", "Industrial Solutions"),
    ]

    # Select some category IDs to populate later
    cur.execute("SELECT id, classification FROM asset_categories;")
    cat_rows = cur.fetchall()  # list of (id, classification)

    for name, date_str, segment in dummy_specs:
        purchase_price = round(uniform(150, 450), 1)
        cur.execute(
            "INSERT INTO acquisitions (company_name, acquisition_date, segment, purchase_price_mil) "
            "VALUES (?, ?, ?, ?);",
            (name, date_str, segment, purchase_price),
        )
        acq_id = cur.lastrowid

        # Randomly assign 6–10 asset lines per acquisition
        n_lines = randint(6, 10)
        chosen = [cat_rows[randint(0, len(cat_rows) - 1)] for _ in range(n_lines)]
        for cat_id, _ in chosen:
            cur.execute(
                "INSERT INTO assets (acquisition_id, category_id, amount_mil) VALUES (?, ?, ?);",
                (acq_id, cat_id, round(uniform(5, 120), 1)),
            )

        # Random liabilities rows (noise)
        for _ in range(randint(2, 5)):
            amount = -round(uniform(5, 110), 1)
            cur.execute(
                "INSERT INTO liabilities (acquisition_id, description, amount_mil) VALUES (?, ?, ?);",
                (acq_id, "miscellaneous liability", amount),
            )


# ---------------------------------------------------------------------------
#  Main generation routine
# ---------------------------------------------------------------------------

def generate_database(db_path: str = "synthetic_finance.db"):
    _rm_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_asset_categories(cur)
    _insert_softer_acquisition(cur)
    _insert_dummy_acquisitions(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
#  CLI helper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Create augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
