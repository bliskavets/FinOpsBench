import argparse
import os
import sqlite3
import random
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the synthetic database generator builds a
richer schema and populates it with more (mostly distracting) data than
the minimal version.  The correct answer – the percentage that the
2013 labour-related deemed claim represents of 2013 total
re-organisation costs – is **still attainable**, but it now requires at
least two reasoning hops:

1. obtain the 2013 labour-related deemed claim amount;
2. compute the 2013 total re-organisation costs by *summing* all 2013
   re-organisation line-items (there is no longer a dedicated “total”
   row in the database).

Additional years and extra, off-topic line-items are inserted to mislead
poorly designed agents and to make the environment more realistic.

Schema
======
1. fiscal_years
   id    INTEGER  PRIMARY KEY
   year  INTEGER  UNIQUE           – e.g. 2013

2. line_item_categories
   id             INTEGER  PRIMARY KEY
   category_key   TEXT     UNIQUE   – e.g. "labour_related_deemed_claim"
   pretty_name    TEXT               – human-readable label

3. reorg_line_items
   id                INTEGER  PRIMARY KEY
   fy_id             INTEGER  REFERENCES fiscal_years(id)
   category_id       INTEGER  REFERENCES line_item_categories(id)
   amount_millions   REAL

Foreign-key enforcement is turned *on* for correctness.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def execute_script(conn: sqlite3.Connection, script: str):
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    ddl = """
    PRAGMA foreign_keys = ON;

    DROP TABLE IF EXISTS reorg_line_items;
    DROP TABLE IF EXISTS line_item_categories;
    DROP TABLE IF EXISTS fiscal_years;

    CREATE TABLE fiscal_years (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL UNIQUE
    );

    CREATE TABLE line_item_categories (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        category_key TEXT UNIQUE NOT NULL,
        pretty_name  TEXT NOT NULL
    );

    CREATE TABLE reorg_line_items (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        fy_id           INTEGER NOT NULL,
        category_id     INTEGER NOT NULL,
        amount_millions REAL NOT NULL,
        FOREIGN KEY (fy_id) REFERENCES fiscal_years(id),
        FOREIGN KEY (category_id) REFERENCES line_item_categories(id)
    );
    """
    execute_script(conn, ddl)


def insert_fiscal_year(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO fiscal_years(year) VALUES (?);", (year,))
    conn.commit()
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
    return cur.fetchone()[0]


def insert_category(conn: sqlite3.Connection, key: str, pretty: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO line_item_categories(category_key, pretty_name) VALUES (?, ?);",
        (key, pretty),
    )
    conn.commit()
    cur.execute("SELECT id FROM line_item_categories WHERE category_key = ?;", (key,))
    return cur.fetchone()[0]


def add_line_item(conn: sqlite3.Connection, fy_id: int, cat_id: int, amount: float):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO reorg_line_items(fy_id, category_id, amount_millions) VALUES (?, ?, ?);",
        (fy_id, cat_id, amount),
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Seed data creation
# ---------------------------------------------------------------------------

# Canonical categories we care about plus some distractors.
CATEGORIES: Dict[str, str] = {
    "labour_related_deemed_claim": "Labour-related deemed claim",
    "aircraft_facility_financing": "Aircraft & facility financing renegotiations / rejections",
    "fair_value_conversion_discount": "Fair value of conversion discount",
    "professional_fees": "Professional fees",
    "other": "Other",
    # Irrelevant/distractor categories
    "tax_adjustment": "Deferred tax adjustments",
    "hedging_gain": "Mark-to-market hedging gain",
    "fleet_impairment": "Fleet impairment charge",
}

# Definitive 2013 numbers (in millions USD) – needed for the answer.
FY2013_VALUES: Dict[str, float] = {
    "labour_related_deemed_claim": 1733,
    "aircraft_facility_financing": 325,
    "fair_value_conversion_discount": 218,
    "professional_fees": 199,
    "other": 180,
}

# Generate pseudo-random (but deterministic) dummy numbers for other years
random.seed(42)

def random_amount(min_val: int = 50, max_val: int = 2000) -> float:
    return float(random.randint(min_val, max_val))


def seed_data(conn: sqlite3.Connection):
    # 1) Insert categories
    cat_ids: Dict[str, int] = {
        key: insert_category(conn, key, pretty) for key, pretty in CATEGORIES.items()
    }

    # 2) Fiscal years we populate
    years = [2011, 2012, 2013, 2014, 2015]
    fy_ids: Dict[int, int] = {year: insert_fiscal_year(conn, year) for year in years}

    # 3) Insert line items
    for year in years:
        for key in CATEGORIES.keys():
            # Use exact values for 2013 for the five canonical categories; otherwise random filler.
            if year == 2013 and key in FY2013_VALUES:
                amount = FY2013_VALUES[key]
            else:
                amount = random_amount()
            add_line_item(conn, fy_ids[year], cat_ids[key], amount)

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Where to store the SQLite database"
    )
    args = parser.parse_args()

    # Ensure the output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Build database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"Augmented synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()