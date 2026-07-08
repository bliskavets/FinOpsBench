import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* SQLite database than the one created in
`synthetic_db_generator.py`.  The goal is to introduce realistic
complexity so that an agent must follow a longer reasoning chain while
retaining the information necessary to answer the target question:
    "North-American Industrial Packaging net sales were what percent of Industrial Packaging sales in 2011?"

Design choices for extra complexity
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
1. Normalized schema    –  four tables instead of one:  segments,
   regions, fiscal_years, and sales.
2. Distractor data      –  dozens of extra rows for other years,
   regions, and segments so that naïve queries may return the wrong
   numbers.
3. Currency variations  –  most sales amounts are stored in millions of
   USD, *except* the Industrial-Packaging rows that are stored **in
   billions**.  A column `unit_multiplier` tells how to convert to
   billions (1 000 for millions, 1 for billions).  Tools will hide this
   implementation detail, but it is an additional pitfall if an agent
   tries to query the DB directly.

Even with these complexities, the specific facts required for the correct
answer are preserved:
    • Industrial Packaging, Global, 2011   → 10.43 (USD billions)
    • Industrial Packaging, North America, 2011 → 8.60 (USD billions)

All other numbers are randomly generated and irrelevant.
"""

# -------------------------------------------------------------------------------------------------
# Helper functions
# -------------------------------------------------------------------------------------------------

def ensure_fresh_db(path: str):
    """Delete an existing DB file so the script is idempotent."""
    if os.path.exists(path):
        os.remove(path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE segments (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            category TEXT  -- purely decorative
        );

        CREATE TABLE regions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            parent_region_id INTEGER,
            FOREIGN KEY (parent_region_id) REFERENCES regions(id)
        );

        CREATE TABLE fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL CHECK(year > 1900)
        );

        CREATE TABLE sales (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id        INTEGER NOT NULL,
            region_id         INTEGER NOT NULL,
            fiscal_year_id    INTEGER NOT NULL,
            amount            REAL    NOT NULL,   -- stored raw
            unit_multiplier   INTEGER NOT NULL,   -- e.g., 1  for billions, 1_000 for millions
            currency          TEXT    NOT NULL    DEFAULT 'USD',
            FOREIGN KEY (segment_id)     REFERENCES segments(id),
            FOREIGN KEY (region_id)      REFERENCES regions(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )
    conn.commit()


# -------------------------------------------------------------------------------------------------
# Data population helpers
# -------------------------------------------------------------------------------------------------

def insert_and_get(cur, table: str, unique_col: str, value):
    """Insert a row if it does not exist and return its id."""
    cur.execute(f"SELECT id FROM {table} WHERE {unique_col} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} ({unique_col}) VALUES (?)", (value,))
    return cur.lastrowid


def seed_reference_data(conn):
    cur = conn.cursor()

    # Segments – include extra distractor ones.
    segments = [
        ("Industrial Packaging", "Packaging"),
        ("Consumer Packaging", "Packaging"),
        ("Printing Papers", "Paper"),
        ("Office Supplies", "Misc"),
        ("Forestry", "Raw Materials"),
    ]
    cur.executemany("INSERT INTO segments (name, category) VALUES (?, ?)", segments)

    # Regions – simple hierarchy with Global root.
    regions = ["Global", "North America", "Europe", "Asia", "Latin America", "Africa"]
    for r in regions:
        cur.execute("INSERT INTO regions (name) VALUES (?)", (r,))

    # Fiscal years 2008-2022 as distractors
    years = list(range(2008, 2023))
    cur.executemany("INSERT INTO fiscal_years (year) VALUES (?)", [(y,) for y in years])

    conn.commit()


def get_id(cur, table: str, col: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {col} = ?", (value,))
    return cur.fetchone()[0]


# -------------------------------------------------------------------------------------------------
# Core seed data – numbers that matter for the task
# -------------------------------------------------------------------------------------------------

def insert_key_sales_rows(conn):
    cur = conn.cursor()

    seg_id = get_id(cur, "segments", "name", "Industrial Packaging")
    yr_id  = get_id(cur, "fiscal_years", "year", 2011)

    # Regions
    global_id = get_id(cur, "regions", "name", "Global")
    na_id     = get_id(cur, "regions", "name", "North America")

    # Insert the two critical rows.  They are stored in *billions* (unit_multiplier = 1)
    rows = [
        (seg_id, global_id, yr_id, 10.43, 1, "USD"),  # Global sales 2011
        (seg_id, na_id,     yr_id,  8.60, 1, "USD"),  # NA sales 2011
    ]
    cur.executemany(
        """
        INSERT INTO sales (segment_id, region_id, fiscal_year_id, amount, unit_multiplier, currency)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


# -------------------------------------------------------------------------------------------------
# Distractor rows generation
# -------------------------------------------------------------------------------------------------

def generate_random_sales(conn):
    cur = conn.cursor()

    # Collect ids
    cur.execute("SELECT id FROM segments")
    segment_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM regions")
    region_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM fiscal_years")
    year_ids = [row[0] for row in cur.fetchall()]

    rng = random.Random(42)  # deterministic
    rows = []
    for _ in range(800):  # plenty of noise
        seg = rng.choice(segment_ids)
        reg = rng.choice(region_ids)
        yr  = rng.choice(year_ids)

        # Skip the key rows we added.
        if (
            seg == get_id(cur, "segments", "name", "Industrial Packaging")
            and yr == get_id(cur, "fiscal_years", "year", 2011)
            and reg in (get_id(cur, "regions", "name", "Global"), get_id(cur, "regions", "name", "North America"))
        ):
            continue

        # Random amounts: choose between millions and billions representation
        if rng.random() < 0.8:  # mostly millions
            amount = round(rng.uniform(100, 20000), 2)  # 100-20 000 millions
            unit   = 1_000  # so 1_000 * billions => millions
        else:
            amount = round(rng.uniform(0.1, 25.0), 2)  # 0.1-25 billions
            unit   = 1
        rows.append((seg, reg, yr, amount, unit, "USD"))

    cur.executemany(
        "INSERT INTO sales (segment_id, region_id, fiscal_year_id, amount, unit_multiplier, currency) VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()


# -------------------------------------------------------------------------------------------------
# Public entry point
# -------------------------------------------------------------------------------------------------

def build_db(path: str):
    ensure_fresh_db(path)
    conn = sqlite3.connect(path)

    create_schema(conn)
    seed_reference_data(conn)
    insert_key_sales_rows(conn)
    generate_random_sales(conn)

    conn.close()


# CLI runner.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create")
    args = parser.parse_args()

    start = datetime.utcnow()
    build_db(args.output)
    duration = (datetime.utcnow() - start).total_seconds()
    print(f"Augmented synthetic DB created at {args.output} (build time: {duration:.2f}s)")