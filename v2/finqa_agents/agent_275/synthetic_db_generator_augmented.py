import argparse
import os
import sqlite3
import random
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the minimal version created
in step-2.  Extra tables, many more rows and additional (irrelevant) categories
are inserted to make tool-reasoning harder for an agent, while still retaining
all information necessary to answer:

    "By what percentage did the Level-3 balance decrease during 2018?"

Schema (summary)
----------------
categories(id PK, name UNIQUE)
balances  (id PK, category_id FK, date TEXT ISO, balance REAL)

Data population strategy
------------------------
1. Several investment categories (level 1, level 2, level 3, cash equivalents,
   fixed income, equities) are created.
2. For each category and every first day of each month in 2017-2019 we store a
   synthetic balance (random, but deterministic via RNG seed).
3. For category *level 3* two **critical** rows are overwritten so they match
   the narrative:
        2018-01-01   278.0
        2018-12-31   230.0
   These are the only rows an agent really needs; all the rest are noise.

Running the script repeatedly will drop any previously-existing tables so the
contents are deterministic.
"""

CATEGORIES = [
    "level 1",
    "level 2",
    "level 3",
    "cash equivalents",
    "fixed income",
    "equities",
]

START_YEAR = 2017
END_YEAR = 2019  # inclusive
FIRST_OF_MONTH = True  # generate snapshots on first day of every month

RNG_SEED = 42  # reproducibility


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def daterange_months(start_year: int, end_year: int):
    """Yield datetime.date objects for the 1st of every month between the
    two years (inclusive).  If FIRST_OF_MONTH is False we could change to daily,
    but monthly keeps DB small while still adding plenty of noise."""
    cur = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 1)
    while cur <= end:
        yield cur.date()
        # advance one month
        if cur.month == 12:
            cur = cur.replace(year=cur.year + 1, month=1)
        else:
            cur = cur.replace(month=cur.month + 1)


# ---------------------------------------------------------------------------
# DB creation / population
# ---------------------------------------------------------------------------

def create_connection(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS balances;")
    cur.execute("DROP TABLE IF EXISTS categories;")

    cur.execute(
        """CREATE TABLE categories (
                id   INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
            );"""
    )

    cur.execute(
        """CREATE TABLE balances (
                id          INTEGER PRIMARY KEY,
                category_id INTEGER NOT NULL,
                date        TEXT    NOT NULL,   -- ISO yyyy-mm-dd
                balance     REAL    NOT NULL,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );"""
    )
    conn.commit()


def populate_categories(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT INTO categories(name) VALUES (?);", [(c,) for c in CATEGORIES])
    conn.commit()


def get_category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    return row[0]


def populate_balances(conn: sqlite3.Connection):
    random.seed(RNG_SEED)
    cur = conn.cursor()

    # Generate noisy synthetic balances for all categories / dates
    for cat in CATEGORIES:
        cat_id = get_category_id(conn, cat)
        for d in daterange_months(START_YEAR, END_YEAR):
            # Fake balance: random number around 500 with moderate variance
            balance = round(random.uniform(200, 800), 2)
            cur.execute(
                "INSERT INTO balances(category_id, date, balance) VALUES (?, ?, ?);",
                (cat_id, d.isoformat(), balance),
            )

    # Overwrite / insert the *true* opening & closing level-3 2018 balances.
    lvl3_id = get_category_id(conn, "level 3")

    # Delete existing monthly placeholder rows for the two specific dates so we
    # can insert the canonical numbers.
    cur.execute(
        "DELETE FROM balances WHERE category_id = ? AND date IN ('2018-01-01','2018-12-31');",
        (lvl3_id,),
    )

    critical_rows = [
        (lvl3_id, "2018-01-01", 278.0),
        (lvl3_id, "2018-12-31", 230.0),
    ]
    cur.executemany(
        "INSERT INTO balances(category_id, date, balance) VALUES (?, ?, ?);",
        critical_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_categories(conn)
        populate_balances(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
