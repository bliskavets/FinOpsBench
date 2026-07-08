import argparse
import sqlite3
import os
import random
from typing import Dict, List, Tuple

"""
Augmented Synthetic DB Generator
--------------------------------
Creates a richer SQLite database for the Troubled-Debt-Restructuring scenario.
The schema is normalised into multiple tables and contains additional, mostly
irrelevant, data to increase the reasoning depth required to obtain the final
answer.

Schema
======
1. years
   - year_id INTEGER  PRIMARY KEY
   - calendar_year INTEGER UNIQUE NOT NULL        -- e.g. 2013

2. categories
   - category_id INTEGER PRIMARY KEY
   - name TEXT UNIQUE NOT NULL                    -- e.g. "nonperforming"
   - broad_class TEXT                             -- e.g. "tdr", "other"

3. tdr_metrics
   - metric_id INTEGER PRIMARY KEY
   - category_id INTEGER NOT NULL  REFERENCES categories(category_id)
   - year_id INTEGER NOT NULL      REFERENCES years(year_id)
   - amount_mn REAL NOT NULL                       -- amount in millions

The information required to answer the target question – the non-performing
amounts for 2012 & 2013 – is stored in `tdr_metrics`, but it must be
retrieved through joins with `years` and `categories`.

Additional misleading data (extra years / categories) is generated so that an
agent cannot obtain the answer with a single trivial query.
"""


# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def make_dirs(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            broad_class TEXT
        );

        CREATE TABLE tdr_metrics (
            metric_id INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL REFERENCES categories(category_id),
            year_id INTEGER NOT NULL REFERENCES years(year_id),
            amount_mn REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_years(conn: sqlite3.Connection, years: List[int]) -> Dict[int, int]:
    """Insert calendar years, return mapping calendar_year ➜ year_id."""
    cur = conn.cursor()
    cur.executemany("INSERT INTO years(calendar_year) VALUES (?);", [(y,) for y in years])
    conn.commit()
    # build mapping
    cur.execute("SELECT year_id, calendar_year FROM years;")
    return {row[1]: row[0] for row in cur.fetchall()}


def insert_categories(conn: sqlite3.Connection, cat_rows: List[Tuple[str, str]]) -> Dict[str, int]:
    """Insert categories, return mapping name ➜ category_id."""
    cur = conn.cursor()
    cur.executemany("INSERT INTO categories(name, broad_class) VALUES (?, ?);", cat_rows)
    conn.commit()
    cur.execute("SELECT category_id, name FROM categories;")
    return {row[1]: row[0] for row in cur.fetchall()}


def insert_metrics(conn: sqlite3.Connection, rows: List[Tuple[int, int, float]]):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO tdr_metrics(category_id, year_id, amount_mn) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    # Re-create from scratch to keep the generator idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    make_dirs(db_path)
    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)

        # ------------------------------------------------------------------
        # 1) Populate dimension tables
        # ------------------------------------------------------------------
        relevant_years = [2010, 2011, 2012, 2013, 2014]  # add distractors
        year_id_map = insert_years(conn, relevant_years)

        category_rows = [
            ("total consumer lending", "tdr"),
            ("total commercial lending", "tdr"),
            ("total tdrs", "tdr"),
            ("nonperforming", "tdr"),
            ("accruing", "tdr"),
            ("credit card", "tdr"),
            # Irrelevant / distractor categories
            ("watchlist", "other"),
            ("performing", "other"),
            ("restructured", "other"),
        ]
        cat_id_map = insert_categories(conn, category_rows)

        # ------------------------------------------------------------------
        # 2) Insert the core data for the task
        # ------------------------------------------------------------------
        core_data = [
            # category, year, amount
            ("nonperforming", 2013, 1511),
            ("nonperforming", 2012, 1589),
            ("total consumer lending", 2013, 2161),
            ("total consumer lending", 2012, 2318),
            ("total commercial lending", 2013, 578),
            ("total commercial lending", 2012, 541),
            ("total tdrs", 2013, 2739),
            ("total tdrs", 2012, 2859),
            ("accruing", 2013, 1062),
            ("accruing", 2012, 1037),
            ("credit card", 2013, 166),
            ("credit card", 2012, 233),
        ]

        metric_rows: List[Tuple[int, int, float]] = [
            (cat_id_map[c], year_id_map[y], amt) for c, y, amt in core_data
        ]

        # ------------------------------------------------------------------
        # 3) Insert distracting data into additional years and categories
        # ------------------------------------------------------------------
        random.seed(42)
        distractor_rows: List[Tuple[int, int, float]] = []
        for cat in ["watchlist", "performing", "restructured"]:
            for yr in relevant_years:
                distractor_rows.append(
                    (
                        cat_id_map[cat],
                        year_id_map[yr],
                        round(random.uniform(100, 2000), 2),
                    )
                )

        # Random values for legitimate TDR categories in years not used in the question
        for cat in [
            "nonperforming",
            "total tdrs",
            "accruing",
            "credit card",
            "total consumer lending",
            "total commercial lending",
        ]:
            for yr in [2010, 2011, 2014]:
                distractor_rows.append(
                    (
                        cat_id_map[cat],
                        year_id_map[yr],
                        round(random.uniform(100, 3000), 2),
                    )
                )

        insert_metrics(conn, metric_rows + distractor_rows)

    finally:
        conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
