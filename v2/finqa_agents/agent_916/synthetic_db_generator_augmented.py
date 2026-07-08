import argparse
import os
import random
import sqlite3
from typing import List, Tuple

###############################################
# synthetic_db_generator_augmented.py
#
# This script generates a more complex sqlite3
# database than the original simple version.
#
# Schema overview
# ---------------
# 1. items        : catalog of financial tax-related items
# 2. fiscal_years : catalog of years (makes indirect lookup necessary)
# 3. metrics      : value for a particular (item, year)
# 4. business_unit: completely unrelated table to act as noise / distraction
# 5. unit_metrics : values by business unit & item (more noise)
#
# The correct answer is still encoded **only** in the metrics
# table, but an agent now needs to resolve the item_id for the
# textual description and the year_id for the calendar year and
# then fetch the corresponding value.
###############################################

ITEMS_OF_INTEREST = [
    "statutory rate applied to income from continuing operations before income taxes",
    "effects of foreign operations including foreign tax credits",
    "change in permanent reinvestment assertion",
    "adjustments to valuation allowances",
    "tax law changes",
    "effective income tax rate on continuing operations",
]

OTHER_RANDOM_ITEMS = [
    "depletion allowance adjustment",
    "intangible drilling costs",
    "stock-based compensation expense",
    "goodwill impairment",
    "foreign currency translation gain/loss",
]

BUSINESS_UNITS = ["North America", "Latin America", "EMEA", "APAC", "Corporate"]


def create_connection(db_file: str):
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id),
            FOREIGN KEY (year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    # Noise tables – not required for the target answer but increase difficulty
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS business_unit (
            unit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unit_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (unit_id) REFERENCES business_unit(unit_id),
            FOREIGN KEY (item_id) REFERENCES items(item_id),
            FOREIGN KEY (year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    conn.commit()


def insert_catalogs(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert items (both needed items and distractors)
    all_items: List[str] = ITEMS_OF_INTEREST + OTHER_RANDOM_ITEMS
    for name in all_items:
        cur.execute("INSERT OR IGNORE INTO items(item_name) VALUES (?);", (name,))

    # Insert fiscal years 2009-2015 to create irrelevant data points
    for yr in range(2009, 2016):
        cur.execute("INSERT OR IGNORE INTO fiscal_years(year) VALUES (?);", (yr,))

    # Insert business units
    for bu in BUSINESS_UNITS:
        cur.execute("INSERT OR IGNORE INTO business_unit(unit_name) VALUES (?);", (bu,))

    conn.commit()


def _get_item_id(conn: sqlite3.Connection, item_name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT item_id FROM items WHERE item_name = ?;", (item_name,))
    return cur.fetchone()[0]


def _get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT year_id FROM fiscal_years WHERE year = ?;", (year,))
    return cur.fetchone()[0]


def populate_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Populate true values for the items of interest (only some years needed)
    target_data: List[Tuple[int, int, float]] = []  # (item_id, year_id, value)

    mapping = {
        2011: {
            "statutory rate applied to income from continuing operations before income taxes": 35,
            "effects of foreign operations including foreign tax credits": 6,
            "change in permanent reinvestment assertion": 5,
            "adjustments to valuation allowances": 14,
            "tax law changes": 1,
            "effective income tax rate on continuing operations": 61,
        },
        2012: {
            "statutory rate applied to income from continuing operations before income taxes": 35,
            "effects of foreign operations including foreign tax credits": 18,
            "change in permanent reinvestment assertion": 2014,
            "adjustments to valuation allowances": 21,
            "tax law changes": 2014,
            "effective income tax rate on continuing operations": 74,
        },
    }

    for yr, items in mapping.items():
        yr_id = _get_year_id(conn, yr)
        for name, val in items.items():
            item_id = _get_item_id(conn, name)
            target_data.append((item_id, yr_id, val))

    cur.executemany(
        "INSERT INTO metrics (item_id, year_id, value) VALUES (?, ?, ?);",
        target_data,
    )

    # Insert lots of noisy metrics for other items/years
    all_item_ids = [row[0] for row in cur.execute("SELECT item_id FROM items;").fetchall()]
    all_year_ids = [row[0] for row in cur.execute("SELECT year_id FROM fiscal_years;").fetchall()]

    noise_rows: List[Tuple[int, int, float]] = []
    random.seed(42)
    for item_id in all_item_ids:
        for year_id in all_year_ids:
            # Skip already inserted target data
            if (item_id, year_id) in {(t[0], t[1]) for t in target_data}:
                continue
            if random.random() < 0.4:  # sparsity – only some combos
                value = random.uniform(0, 3000)
                noise_rows.append((item_id, year_id, round(value, 2)))

    if noise_rows:
        cur.executemany(
            "INSERT INTO metrics (item_id, year_id, value) VALUES (?, ?, ?);",
            noise_rows,
        )

    # Insert noisy unit metrics to unrelated table
    unit_ids = [row[0] for row in cur.execute("SELECT unit_id FROM business_unit;").fetchall()]
    noise_unit_rows = []
    for unit_id in unit_ids:
        for item_id in all_item_ids:
            for year_id in all_year_ids:
                if random.random() < 0.15:
                    noise_unit_rows.append((unit_id, item_id, year_id, random.uniform(0, 500)))

    if noise_unit_rows:
        cur.executemany(
            "INSERT INTO unit_metrics (unit_id, item_id, year_id, value) VALUES (?, ?, ?, ?);",
            noise_unit_rows,
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite3 database will be stored",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create & populate DB
    if os.path.exists(args.output):
        os.remove(args.output)  # recreate from scratch to ensure determinism

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        insert_catalogs(conn)
        populate_metrics(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()