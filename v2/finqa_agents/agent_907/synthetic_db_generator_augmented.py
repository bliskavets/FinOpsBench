import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite data-base that models contractual obligations in a
more relational (and distractingly noisy) fashion than the minimalist version
used in the initial environment.

Schema
======
1. obligation_categories
   id   INTEGER  PRIMARY KEY AUTOINCREMENT
   name TEXT     UNIQUE NOT NULL               -- e.g. "long-term debt obligations"

2. periods
   id    INTEGER  PRIMARY KEY AUTOINCREMENT
   label TEXT     UNIQUE NOT NULL              -- "total", "2007", ...
   sort_key INTEGER                           -- helps ordering (noise)

3. obligations
   id           INTEGER PRIMARY KEY AUTOINCREMENT
   category_id  INTEGER NOT NULL              -- FK -> obligation_categories.id
   period_id    INTEGER NOT NULL              -- FK -> periods.id
   amount_mn    REAL NOT NULL                -- value in millions
   FOREIGN KEY(category_id) REFERENCES obligation_categories(id),
   FOREIGN KEY(period_id)   REFERENCES periods(id)

4. suppliers  (completely irrelevant for the task, added for extra noise)
   id          INTEGER PRIMARY KEY AUTOINCREMENT
   name        TEXT
   country     TEXT

5. supplier_contracts  (irrelevant as well)
   id             INTEGER PRIMARY KEY AUTOINCREMENT
   supplier_id    INTEGER  -- FK -> suppliers.id
   contract_value REAL
   start_year     INTEGER

Only tables 1-3 are actually required to reach the answer, yet the presence of
tables 4-5 and additional rows is intended to mislead simplistic strategies
that would crawl *all* data indiscriminately.
"""

# ----------------------------------------------------------------------------
# Data that will be inserted
# ----------------------------------------------------------------------------
CATEGORIES: List[Tuple[str]] = [
    ("long-term debt obligations",),
    ("lease obligations",),
    ("purchase obligations",),
    ("interest expenses",),  # noise
]

PERIODS: List[Tuple[str, int]] = [
    ("total", 0),
    ("2006", 2006),
    ("2007", 2007),
    ("2008", 2008),
    ("2009", 2009),
    ("2010", 2010),
    ("thereafter", 9999),  # sort_key 9999 just to put it last
]

# (category_name, period_label, amount_mn)
OBLIGATIONS: List[Tuple[str, str, float]] = [
    # ---- long-term debt obligations (true protagonists) ----
    ("long-term debt obligations", "total",      4033),
    ("long-term debt obligations", "2006",        119),
    ("long-term debt obligations", "2007",       1222),
    ("long-term debt obligations", "2008",        200),
    ("long-term debt obligations", "2009",          2),
    ("long-term debt obligations", "2010",        529),
    ("long-term debt obligations", "thereafter", 1961),

    # ---- some distractors ----
    ("lease obligations",         "total",      1150),
    ("lease obligations",         "2006",        438),
    ("lease obligations",         "2007",        190),
    ("purchase obligations",      "total",       992),
    ("purchase obligations",      "2007",         28),
    ("interest expenses",         "total",        77),   # random noise
]

# Completely irrelevant supplier data for extra noise
SUPPLIERS: List[Tuple[str, str]] = [
    ("Globex Corp", "USA"),
    ("Initech", "Canada"),
]

SUPPLIER_CONTRACTS: List[Tuple[int, float, int]] = [
    (1, 25.0, 2022),
    (2, 17.5, 2023),
]

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def safe_makedirs(path: str) -> None:
    if path and not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def create_tables(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS obligation_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS periods (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            label    TEXT UNIQUE NOT NULL,
            sort_key INTEGER
        );

        CREATE TABLE IF NOT EXISTS obligations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            period_id   INTEGER NOT NULL,
            amount_mn   REAL    NOT NULL,
            FOREIGN KEY(category_id) REFERENCES obligation_categories(id),
            FOREIGN KEY(period_id)   REFERENCES periods(id)
        );

        -- Noise tables ------------------------------------------------
        CREATE TABLE IF NOT EXISTS suppliers (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT,
            country TEXT
        );

        CREATE TABLE IF NOT EXISTS supplier_contracts (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id    INTEGER,
            contract_value REAL,
            start_year     INTEGER,
            FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
        );
        """
    )


def populate_reference_tables(cur: sqlite3.Cursor) -> None:
    # obligation_categories
    cur.executemany("INSERT OR IGNORE INTO obligation_categories(name) VALUES (?);", CATEGORIES)
    # periods
    cur.executemany("INSERT OR IGNORE INTO periods(label, sort_key) VALUES (?, ?);", PERIODS)


def populate_obligations(cur: sqlite3.Cursor) -> None:
    # We need category_id and period_id look-ups
    cur.execute("SELECT id, name FROM obligation_categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, label FROM periods;")
    period_map = {label: pid for pid, label in cur.fetchall()}

    rows = [
        (
            cat_map[cat_name],
            period_map[period_lbl],
            amount
        )
        for cat_name, period_lbl, amount in OBLIGATIONS
    ]

    cur.executemany(
        "INSERT INTO obligations(category_id, period_id, amount_mn) VALUES (?, ?, ?);",
        rows,
    )


def populate_noise_tables(cur: sqlite3.Cursor) -> None:
    cur.executemany("INSERT INTO suppliers(name, country) VALUES (?, ?);", SUPPLIERS)
    # We assume supplier IDs start at 1 in insertion order
    cur.executemany(
        "INSERT INTO supplier_contracts(supplier_id, contract_value, start_year) VALUES (?, ?, ?);",
        SUPPLIER_CONTRACTS,
    )


def build_database(db_path: str) -> None:
    safe_makedirs(os.path.dirname(db_path) or ".")

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh start each time
    cur.executescript(
        """
        DROP TABLE IF EXISTS supplier_contracts;
        DROP TABLE IF EXISTS suppliers;
        DROP TABLE IF EXISTS obligations;
        DROP TABLE IF EXISTS obligation_categories;
        DROP TABLE IF EXISTS periods;
        """
    )

    create_tables(cur)
    populate_reference_tables(cur)
    populate_obligations(cur)
    populate_noise_tables(cur)

    conn.commit()
    conn.close()

# ----------------------------------------------------------------------------
# CLI entry point
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic_finance.db with additional noise and a relational schema.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
