import argparse
import sqlite3
from pathlib import Path
from random import randint, choice, seed

"""Synthetic DB Generator – Augmented Version
------------------------------------------------
This script produces a *richer* SQLite schema than the minimal version that
existed in synthetic_db_generator.py.  Additional tables, columns and many
irrelevant rows are introduced to make automated reasoning harder while still
keeping the information required to answer the question reachable (albeit via
more hops when higher-level tools are used).

Schema (star-schema-ish):

1. years
   year INTEGER PRIMARY KEY

2. expenditure_categories
   category_id INTEGER PRIMARY KEY AUTOINCREMENT,
   name TEXT NOT NULL UNIQUE,
   bucket TEXT        -- e.g. 'capital', 'operational', etc.

3. capex_fact
   year        INTEGER  REFERENCES years(year),
   category_id INTEGER  REFERENCES expenditure_categories(category_id),
   amount      INTEGER,      -- amount stored *in thousands USD*
   currency    TEXT,         -- 3-letter code, always 'USD' for relevant rows
   PRIMARY KEY (year, category_id)

4. fx_rates  (NOT used in the correct plan – pure distraction)
   year INTEGER,
   currency TEXT,
   rate_to_usd REAL,
   PRIMARY KEY(year, currency)
"""

CAPEX_DATA_CORE = [
    # year, category, amount (thousands USD)
    (2002, "tenant improvements", 28011),
    (2002, "leasing costs", 17975),
    (2002, "building improvements", 13373),
    (2002, "totals", 59359),

    (2001, "tenant improvements", 18416),
    (2001, "leasing costs", 13845),
    (2001, "building improvements", 10873),
    (2001, "totals", 43134),

    (2000, "tenant improvements", 31955),
    (2000, "leasing costs", 17530),
    (2000, "building improvements", 6804),
    (2000, "totals", 56289),
]

# Additional random/irrelevant rows to increase noise
EXTRA_CATEGORIES = [
    "headquarters renovation",
    "IT infrastructure",
    "acquisition fees",
    "green energy upgrades",
    "operating leases",
]

ADDITIONAL_YEARS = list(range(1995, 2005))  # will include the already present ones

seed(42)  # deterministic noise


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        PRAGMA foreign_keys = ON;
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expenditure_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            bucket TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capex_fact (
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            currency TEXT NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY(year) REFERENCES years(year),
            FOREIGN KEY(category_id) REFERENCES expenditure_categories(category_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            year INTEGER,
            currency TEXT,
            rate_to_usd REAL,
            PRIMARY KEY(year, currency)
        );
        """
    )

    conn.commit()


def ensure_years(conn: sqlite3.Connection, years):
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO years(year) VALUES (?);", [(y,) for y in years])
    conn.commit()


def ensure_categories(conn: sqlite3.Connection, categories_with_buckets):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR IGNORE INTO expenditure_categories(name, bucket) VALUES (?, ?);
        """,
        categories_with_buckets,
    )
    conn.commit()


def populate_core_capex(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Map category names to category_id
    cur.execute("SELECT category_id, name FROM expenditure_categories;")
    mapping = {name: cid for cid, name in cur.fetchall()}

    fact_rows = []
    for year, cat, amt in CAPEX_DATA_CORE:
        cid = mapping[cat]
        fact_rows.append((year, cid, amt, "USD"))

    cur.executemany(
        """
        INSERT OR REPLACE INTO capex_fact(year, category_id, amount, currency)
        VALUES (?, ?, ?, ?);
        """,
        fact_rows,
    )
    conn.commit()


def populate_noise_capex(conn: sqlite3.Connection):
    """Insert a bunch of irrelevant rows to muddy the water."""
    cur = conn.cursor()
    cur.execute("SELECT category_id, name FROM expenditure_categories;")
    mapping = {name: cid for cid, name in cur.fetchall()}

    rows = []
    for year in ADDITIONAL_YEARS:
        for cat in EXTRA_CATEGORIES:
            # Random noise between 5,000 and 40,000 (thousands USD)
            amount = randint(5000, 40000)
            currency = choice(["USD", "EUR", "GBP"])
            rows.append((year, mapping[cat], amount, currency))

    cur.executemany(
        """
        INSERT OR REPLACE INTO capex_fact(year, category_id, amount, currency)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def populate_fx_rates(conn: sqlite3.Connection):
    """Add fake FX rates for noise (not used in computation)."""
    cur = conn.cursor()
    rates = []
    for year in ADDITIONAL_YEARS:
        rates.extend(
            [
                (year, "USD", 1.0),
                (year, "EUR", 1.1 + randint(-5, 5) * 0.01),
                (year, "GBP", 1.3 + randint(-5, 5) * 0.01),
            ]
        )
    cur.executemany(
        "INSERT OR IGNORE INTO fx_rates(year, currency, rate_to_usd) VALUES (?, ?, ?);",
        rates,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)

        # ------------------------------------------------------------------
        # Step-1: Populate dimension tables.
        # ------------------------------------------------------------------
        ensure_years(conn, ADDITIONAL_YEARS)

        # Core + extra categories with arbitrary bucket assignments
        categories_with_buckets = [
            ("tenant improvements", "capital"),
            ("leasing costs", "capital"),
            ("building improvements", "capital"),
            ("totals", "capital"),
        ] + [(cat, choice(["capital", "operational"])) for cat in EXTRA_CATEGORIES]

        ensure_categories(conn, categories_with_buckets)

        # ------------------------------------------------------------------
        # Step-2: Populate fact tables.
        # ------------------------------------------------------------------
        populate_core_capex(conn)
        populate_noise_capex(conn)

        # ------------------------------------------------------------------
        # Step-3: Add FX rates (pure noise).
        # ------------------------------------------------------------------
        populate_fx_rates(conn)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
