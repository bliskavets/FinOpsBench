import argparse
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* version makes the database structure richer and more noisy so
that the path to the correct answer (17.5) is a bit longer and harder to
identify.

Schema overview
===============
1. sources
   id INTEGER PRIMARY KEY
   name TEXT UNIQUE NOT NULL                -- e.g. "subsidiaries", "affiliates"
   category TEXT NOT NULL                   -- arbitrary grouping / noise

2. fiscal_years
   id INTEGER PRIMARY KEY
   year INTEGER UNIQUE NOT NULL             -- 2001, 2002, ...

3. dividend_records
   id INTEGER PRIMARY KEY
   source_id INTEGER    NOT NULL  REFERENCES sources(id)
   fiscal_year_id INTEGER NOT NULL REFERENCES fiscal_years(id)
   amount REAL NOT NULL                     -- in millions

4. guarantees (irrelevant to the answer, added as distraction)
   id INTEGER PRIMARY KEY
   agreement_name TEXT
   exposure REAL
   year INTEGER

5. letters_of_credit (irrelevant distraction)
   id INTEGER PRIMARY KEY
   counterparty TEXT
   amount REAL
   issue_year INTEGER

Only a subset of the rows that live in dividend_records is actually needed
for answering the question, namely the rows for:
    (subsidiaries, 2002)  –  771
    (affiliates,   2002)  –   44
All other rows exist purely to add clutter.
"""

# ---------------------------------------------------------------------------
# Hard-coded ground-truth numbers that matter for the QA pair
# ---------------------------------------------------------------------------
TRUE_DIVIDENDS = {
    ("subsidiaries", 2001): 1038,
    ("subsidiaries", 2002):  771,
    ("subsidiaries", 2003):  807,
    ("affiliates",   2001):   21,
    ("affiliates",   2002):   44,
    ("affiliates",   2003):   43,
}

ADDITIONAL_SOURCES = [
    ("joint ventures", "related_party"),
    ("non-controlling interests", "related_party"),
    ("corporate treasury", "internal"),
]

ADDITIONAL_YEARS = [2004, 2005]

# Helper --------------------------------------------------------------------

def execute_many(conn: sqlite3.Connection, sql: str, params: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(sql, params)
    conn.commit()

# ---------------------------------------------------------------------------
# Database creation routines
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(source_id) REFERENCES sources(id),
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )

    # Distraction tables ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS guarantees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agreement_name TEXT,
            exposure REAL,
            year INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS letters_of_credit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            counterparty TEXT,
            amount REAL,
            issue_year INTEGER
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data population routines
# ---------------------------------------------------------------------------

def insert_reference_data(conn: sqlite3.Connection):
    """Insert rows into `sources` and `fiscal_years`."""
    sources_rows = [
        ("subsidiaries", "related_party"),
        ("affiliates", "related_party"),
    ] + ADDITIONAL_SOURCES

    execute_many(conn, "INSERT OR IGNORE INTO sources (name, category) VALUES (?, ?);", sources_rows)

    years = sorted({y for (_, y) in TRUE_DIVIDENDS.keys()} | set(ADDITIONAL_YEARS))
    year_rows = [(y,) for y in years]
    execute_many(conn, "INSERT OR IGNORE INTO fiscal_years (year) VALUES (?);", year_rows)


def get_source_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM sources WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Source '{name}' not found in DB (this should not happen).")
    return int(row[0])


def get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year '{year}' not found in DB (this should not happen).")
    return int(row[0])


def insert_dividend_records(conn: sqlite3.Connection):
    """Populate `dividend_records` with both true rows and lots of noise."""
    rows = []
    # True, relevant rows
    for (src_name, yr), amount in TRUE_DIVIDENDS.items():
        src_id = get_source_id(conn, src_name)
        yr_id = get_year_id(conn, yr)
        rows.append((src_id, yr_id, amount))

    # Add random noise rows for additional sources & years -------------------
    random.seed(42)
    cursor = conn.cursor()
    src_ids = [get_source_id(conn, n) for n, _ in ADDITIONAL_SOURCES]
    year_ids = [get_year_id(conn, y) for y in ADDITIONAL_YEARS]
    for src_id in src_ids:
        for yr_id in year_ids:
            fake_amount = round(random.uniform(10, 1200), 2)
            rows.append((src_id, yr_id, fake_amount))

    execute_many(
        conn,
        "INSERT INTO dividend_records (source_id, fiscal_year_id, amount) VALUES (?, ?, ?);",
        rows,
    )


# Distraction tables population ---------------------------------------------

def insert_noise_tables(conn: sqlite3.Connection):
    guarantees_rows = [
        ("Project Alpha", 100.0, 2003),
        ("Acquisition Beta", 250.5, 2004),
        ("Power Purchase Gamma", 75.0, 2002),
    ]
    execute_many(conn, "INSERT INTO guarantees (agreement_name, exposure, year) VALUES (?, ?, ?);", guarantees_rows)

    loc_rows = [
        ("Bank of Nowhere", 36.0, 2003),
        ("Imaginary Bank", 12.5, 2002),
        ("Vaporware Capital", 4.0, 2003),
    ]
    execute_many(conn, "INSERT INTO letters_of_credit (counterparty, amount, issue_year) VALUES (?, ?, ?);", loc_rows)

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_reference_data(conn)
        insert_dividend_records(conn)
        insert_noise_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
