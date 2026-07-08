import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic database generator
--------------------------------------
This version introduces a small relational schema instead of the single‐table
layout used in the basic environment.  The data that leads to the correct
answer (AOCE values for 2006 and 2007) is now spread across three tables, so
an agent must execute at least two joins to recover it.  Additional metrics
and years are inserted to create plausible yet irrelevant distractions.

Schema overview
===============
1. years
   id   INTEGER PRIMARY KEY AUTOINCREMENT
   year INTEGER UNIQUE NOT NULL

2. metric_categories
   id   INTEGER PRIMARY KEY AUTOINCREMENT
   name TEXT UNIQUE NOT NULL      -- e.g. «Equity», «Income Statement»

3. annual_metrics
   id           INTEGER PRIMARY KEY AUTOINCREMENT
   year_id      INTEGER NOT NULL              REFERENCES years(id)
   category_id  INTEGER NOT NULL              REFERENCES metric_categories(id)
   metric_name  TEXT NOT NULL                 -- e.g. «AOCE», «Revenue»
   value_mn     REAL NOT NULL                 -- value (millions USD)

Only the AOCE rows are necessary to compute the answer, but we also add
Revenue and Net Income figures to complicate the search space.
"""

# Ground-truth AOCE values needed for the task
_AOCE_VALUES = {
    2003: 25.0,
    2004: 33.2,
    2005: -100.7,
    2006: -29.5,
    2007: 106.9,
    2008: 120.4,
    2009: 80.1,
}

# Helper – generate a pseudo-realistic random figure in millions
_random_metric = lambda: round(random.uniform(500, 12_000), 1)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metric_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS annual_metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL REFERENCES years(id),
            category_id  INTEGER NOT NULL REFERENCES metric_categories(id),
            metric_name  TEXT NOT NULL,
            value_mn     REAL NOT NULL,
            UNIQUE (year_id, metric_name)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert years
    for yr in sorted(_AOCE_VALUES.keys() | {2010, 2011}):  # add extra distractor years
        cur.execute("INSERT OR IGNORE INTO years(year) VALUES (?);", (yr,))

    # Insert metric categories
    for cat in ("Equity", "Income Statement", "Balance Sheet"):
        cur.execute("INSERT OR IGNORE INTO metric_categories(name) VALUES (?);", (cat,))

    # Retrieve helper dicts for FK lookup
    cur.execute("SELECT id, year FROM years;")
    year_id_map = {year: id_ for id_, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM metric_categories;")
    cat_id_map = {name: id_ for id_, name in cur.fetchall()}

    # Insert AOCE metrics (category = Equity)
    for yr, aoce_val in _AOCE_VALUES.items():
        cur.execute(
            """
            INSERT OR REPLACE INTO annual_metrics (year_id, category_id, metric_name, value_mn)
            VALUES (?, ?, ?, ?);
            """,
            (
                year_id_map[yr],
                cat_id_map["Equity"],
                "AOCE",
                aoce_val,
            ),
        )

    # Insert distractor metrics for every year
    for yr in year_id_map:
        yr_id = year_id_map[yr]
        # Revenue (Income Statement)
        cur.execute(
            "INSERT OR IGNORE INTO annual_metrics (year_id, category_id, metric_name, value_mn) VALUES (?, ?, ?, ?);",
            (yr_id, cat_id_map["Income Statement"], "Revenue", _random_metric()),
        )
        # Net Income (Income Statement)
        cur.execute(
            "INSERT OR IGNORE INTO annual_metrics (year_id, category_id, metric_name, value_mn) VALUES (?, ?, ?, ?);",
            (yr_id, cat_id_map["Income Statement"], "Net Income", _random_metric() / 10),
        )
        # Total Assets (Balance Sheet)
        cur.execute(
            "INSERT OR IGNORE INTO annual_metrics (year_id, category_id, metric_name, value_mn) VALUES (?, ?, ?, ?);",
            (yr_id, cat_id_map["Balance Sheet"], "Total Assets", _random_metric() * 2),
        )

    conn.commit()


def generate_database(output_path: str):
    db_path = Path(output_path)
    if db_path.exists():
        db_path.unlink()  # Overwrite for idempotency

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of SQLite DB file to create/overwrite (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # For reproducibility in CI environments
    random.seed(42)

    generate_database(args.output)


if __name__ == "__main__":
    main()
