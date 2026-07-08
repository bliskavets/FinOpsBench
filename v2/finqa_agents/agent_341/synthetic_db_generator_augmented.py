"""synthetic_db_generator_augmented.py

Augmented database generator for the contractual–obligations scenario.  This
version purposefully decomposes information across multiple relational tables
and injects additional, distracting data in order to increase the reasoning
complexity for agentic models.

Tables created
==============
1. categories
   - id          INTEGER  PK
   - name        TEXT     UNIQUE, e.g. "long-term debt"
   - kind        TEXT     (arbitrary descriptor; not needed for answer)

2. obligation_periods
   - id          INTEGER  PK
   - label       TEXT     UNIQUE, e.g. "TOTAL", "2013–2014"
   - start_year  INTEGER  Nullable – first calendar year covered
   - end_year    INTEGER  Nullable – last calendar year covered (NULL ⇒ open-ended)

3. obligation_amounts
   - id           INTEGER  PK
   - category_id  INTEGER  FK → categories(id)
   - period_id    INTEGER  FK → obligation_periods(id)
   - amount       REAL     Monetary amount in millions of USD

4. debt_issuances (distractor)
   --------------  Not useful for the task; included to increase search space.

The required answer (ratio = 0.32) is still obtainable by summing / selecting
rows where obligation_periods.label == "TOTAL".
"""
import os
import sqlite3
from argparse import ArgumentParser, Namespace
from typing import List, Tuple, Optional

DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# Data definitions
###############################################################################

# Core categories that appear in the scenario’s table
CORE_CATEGORIES: List[Tuple[str, str]] = [
    ("long-term debt", "debt"),
    ("interest payments on long-term debt", "interest"),
    ("operating leases", "lease"),
    ("purchase obligations", "purchase"),
    ("other long-term liabilities", "liability"),
    ("total contractual obligations", "summary"),
]

# Additional irrelevant categories to distract an agent (values are fictitious)
EXTRA_CATEGORIES: List[Tuple[str, str]] = [
    ("short-term debt", "debt"),
    ("maintenance reserves", "reserve"),
    ("capital expenditures", "capex"),
    ("share repurchase program", "equity"),
]

ALL_CATEGORIES = CORE_CATEGORIES + EXTRA_CATEGORIES

# Period definitions.  None for end_year means open-ended
PERIODS: List[Tuple[str, Optional[int], Optional[int]]] = [
    ("TOTAL", None, None),
    ("2012", 2012, 2012),
    ("2013-2014", 2013, 2014),
    ("2015-2016", 2015, 2016),
    ("2017+", 2017, None),
]

# Monetary amounts (in millions) for the *core* categories.  Only TOTAL is
# really needed for the ratio, but we populate the full 5-period grid for
# completeness.  Extra categories will get random-ish filler values.
CORE_AMOUNTS = {
    "long-term debt":        [1859, 29, 129, 396, 1305],
    "interest payments on long-term debt": [854, 112, 219, 202, 321],
    "operating leases":      [124, 21, 32, 23, 48],
    "purchase obligations":  [2425, 1409, 763, 209, 44],
    "other long-term liabilities": [587, 66, 96, 67, 358],
    "total contractual obligations": [5849, 1637, 1239, 897, 2076],
}

# Filler amounts for the extra categories (pure distractions)
EXTRA_AMOUNTS = {
    "short-term debt":        [350, 120, 110, 80, 40],
    "maintenance reserves":   [90, 30, 25, 20, 15],
    "capital expenditures":   [500, 200, 150, 100, 50],
    "share repurchase program": [600, 200, 150, 100, 150],
}

###############################################################################
# Schema creation helpers
###############################################################################


def create_schema(conn: sqlite3.Connection):
    """Create all tables and indices for the augmented schema."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    UNIQUE NOT NULL,
            kind TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_periods (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            label      TEXT    UNIQUE NOT NULL,
            start_year INTEGER,
            end_year   INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_amounts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL REFERENCES categories(id),
            period_id   INTEGER NOT NULL REFERENCES obligation_periods(id),
            amount      REAL    NOT NULL
        );
        """
    )

    # Distractor table – never used in the correct plan
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_issuances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_date    TEXT NOT NULL,
            principal     REAL NOT NULL,
            coupon_rate   REAL NOT NULL,
            maturity_year INTEGER NOT NULL
        );
        """
    )

    conn.commit()

###############################################################################
# Data-population helpers
###############################################################################

def populate_categories(conn: sqlite3.Connection):
    conn.executemany(
        "INSERT OR IGNORE INTO categories (name, kind) VALUES (?, ?);",
        ALL_CATEGORIES,
    )
    conn.commit()


def populate_periods(conn: sqlite3.Connection):
    conn.executemany(
        "INSERT OR IGNORE INTO obligation_periods (label, start_year, end_year) VALUES (?, ?, ?);",
        PERIODS,
    )
    conn.commit()


def _category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Category '{name}' not found after insertion.")
    return row[0]


def _period_id(conn: sqlite3.Connection, label: str) -> int:
    cur = conn.execute("SELECT id FROM obligation_periods WHERE label = ?;", (label,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Period '{label}' not found after insertion.")
    return row[0]


def populate_amounts(conn: sqlite3.Connection):
    insert_sql = """
        INSERT INTO obligation_amounts (category_id, period_id, amount) VALUES (?, ?, ?);
    """

    # Helper to insert grid amounts
    def insert_grid(category: str, values: List[float]):
        for idx, amount in enumerate(values):
            period_label = PERIODS[idx][0]
            conn.execute(
                insert_sql,
                (_category_id(conn, category), _period_id(conn, period_label), amount),
            )

    for cat, values in CORE_AMOUNTS.items():
        insert_grid(cat, values)
    for cat, values in EXTRA_AMOUNTS.items():
        insert_grid(cat, values)

    conn.commit()


def populate_distractor_issuances(conn: sqlite3.Connection):
    # Simple, fake issuances
    issuances = [
        ("2011-03-15", 500, 3.25, 2021),
        ("2012-07-30", 750, 4.10, 2024),
        ("2013-11-05", 1200, 5.00, 2033),
    ]
    conn.executemany(
        "INSERT INTO debt_issuances (issue_date, principal, coupon_rate, maturity_year) VALUES (?, ?, ?, ?);",
        issuances,
    )
    conn.commit()

###############################################################################
# Entry point
###############################################################################

def generate_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_categories(conn)
        populate_periods(conn)
        populate_amounts(conn)
        populate_distractor_issuances(conn)
        print(f"Augmented synthetic finance database generated at: {db_path}")


def main(args: Namespace):
    db_path = args.output if args.output else DEFAULT_DB_PATH
    generate_database(db_path)


if __name__ == "__main__":
    parser = ArgumentParser(description="Generate an augmented synthetic finance SQLite database for the contractual-obligations scenario.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be created.")
    main(parser.parse_args())
