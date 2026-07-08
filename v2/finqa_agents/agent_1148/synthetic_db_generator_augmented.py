import argparse
import sqlite3
import random
from datetime import datetime

"""
This *augmented* database generator significantly complicates the simple
schema that existed in `synthetic_db_generator.py`.

Key design choices for extra difficulty:

1. **Normalisation** –  Data are split across three main tables (`categories`,
   `periods`, `commitments`) and several helper tables.  Retrieving the amount
   for a given category & period now requires at least two joins.
2. **Aliases / Noise** –  Categories can have multiple textual aliases and
   there are additional categories and periods that are *not* required for the
   target question but look similar (e.g., ‟long-term debt – principal”).
3. **Derived vs. Explicit Periods** –  The "total" line is stored as a normal
   period row so that an agent has to treat it just like any other period
   rather than relying on a dedicated column.
4. **Irrelevant tables** –  Extra tables (e.g., `fx_rates`, `company_meta`)
   are added so that a naïve tool exposing *all* tables would give the agent
   more distraction.

Despite the above, the critical path to reach the correct answer is still
present:  the agent can join `categories` → `category_aliases` (optional) →
`commitments` → `periods` and obtain the 2019 and *total* figures for
"long-term debt including interest".
"""

################################################################################
# Helper data (ground-truth numbers copied from the original markdown table)
################################################################################

_ORIGINAL_DATA = {
    "long-term debt including interest": {
        "2019": 508.0,
        "2020-2021": 1287.0,
        "2022-2023": 3257.0,
        "thereafter": 8167.0,
        "total": 13219.0,
    },
    "operating leases": {
        "2019": 167.0,
        "2020-2021": 244.0,
        "2022-2023": 159.0,
        "thereafter": 119.0,
        "total": 689.0,
    },
    "data acquisition": {
        "2019": 289.0,
        "2020-2021": 467.0,
        "2022-2023": 135.0,
        "thereafter": 4.0,
        "total": 895.0,
    },
    "purchase obligations": {
        "2019": 17.0,
        "2020-2021": 22.0,
        "2022-2023": 15.0,
        "thereafter": 8.0,
        "total": 62.0,
    },
    "commitments to unconsolidated affiliates": {
        "2019": 2014.0,
        "2020-2021": 2014.0,
        "2022-2023": 2014.0,
        "thereafter": 2014.0,
        "total": 2014.0,
    },
    "benefit obligations": {
        "2019": 25.0,
        "2020-2021": 27.0,
        "2022-2023": 29.0,
        "thereafter": 81.0,
        "total": 162.0,
    },
    "uncertain income tax positions": {
        "2019": 17.0,
        "2020-2021": 2014.0,
        "2022-2023": 2014.0,
        "thereafter": 2014.0,
        "total": 17.0,
    },
}

_EXTRA_CATEGORIES = [
    "long-term debt – principal",
    "short-term borrowings",
    "interest rate swaps",
    "foreign exchange forwards",
    "capital leases",
    "equipment purchases",
]

_PERIOD_DEFS = [
    ("2019", 2019, 2019),
    ("2020-2021", 2020, 2021),
    ("2022-2023", 2022, 2023),
    ("thereafter", 2024, None),  # None = open-ended
    ("total", None, None),
]

################################################################################
# Schema creation helpers
################################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core tables
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS category_aliases (
            alias TEXT PRIMARY KEY,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL,
            start_year INTEGER,
            end_year INTEGER
        );

        CREATE TABLE IF NOT EXISTS commitments (
            category_id INTEGER NOT NULL,
            period_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (category_id, period_id),
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );

        -- Distractor tables --------------------------------------------------
        CREATE TABLE IF NOT EXISTS fx_rates (
            currency TEXT,
            year INTEGER,
            rate REAL,
            PRIMARY KEY (currency, year)
        );

        CREATE TABLE IF NOT EXISTS company_meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    conn.commit()


def seed_periods(cur: sqlite3.Cursor):
    cur.executemany(
        "INSERT OR IGNORE INTO periods(label, start_year, end_year) VALUES (?, ?, ?);",
        _PERIOD_DEFS,
    )


def _get_period_id(cur: sqlite3.Cursor, label: str) -> int:
    cur.execute("SELECT id FROM periods WHERE label = ?;", (label,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Period '{label}' missing in DB even after seeding.")
    return row[0]


def seed_categories_and_commitments(cur: sqlite3.Cursor):
    # 1. Seed MAIN categories
    for cat_name in _ORIGINAL_DATA.keys():
        cur.execute(
            "INSERT OR IGNORE INTO categories(name, description) VALUES (?, ?);",
            (cat_name, f"Commitment category: {cat_name}"),
        )

    # 2. Seed EXTRA categories (noise) with random amounts
    for cat_name in _EXTRA_CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO categories(name, description) VALUES (?, ?);",
            (cat_name, f"Extra / noise category: {cat_name}"),
        )

    # 3. Seed aliases (for both helpful and distracting spellings)
    for cat_name in list(_ORIGINAL_DATA.keys()) + _EXTRA_CATEGORIES:
        cat_id = _get_category_id(cur, cat_name)
        # identity alias
        cur.execute(
            "INSERT OR IGNORE INTO category_aliases(alias, category_id) VALUES (?, ?);",
            (cat_name, cat_id),
        )
        # add a lowercase alias if different
        if cat_name.lower() != cat_name:
            cur.execute(
                "INSERT OR IGNORE INTO category_aliases(alias, category_id) VALUES (?, ?);",
                (cat_name.lower(), cat_id),
            )
        # add a random whitespace variant alias (noise)
        if " " in cat_name:
            alias_variant = cat_name.replace(" ", "  ")  # double-space
            cur.execute(
                "INSERT OR IGNORE INTO category_aliases(alias, category_id) VALUES (?, ?);",
                (alias_variant, cat_id),
            )

    # 4. Seed commitments for the original table rows
    for cat_name, period_map in _ORIGINAL_DATA.items():
        cat_id = _get_category_id(cur, cat_name)
        for period_label, amount in period_map.items():
            period_id = _get_period_id(cur, period_label)
            cur.execute(
                "INSERT OR REPLACE INTO commitments(category_id, period_id, amount) VALUES (?, ?, ?);",
                (cat_id, period_id, amount),
            )

    # 5. Seed random commitments for the EXTRA categories (noise)
    random.seed(42)
    for cat_name in _EXTRA_CATEGORIES:
        cat_id = _get_category_id(cur, cat_name)
        for period_label, _, _ in _PERIOD_DEFS:
            period_id = _get_period_id(cur, period_label)
            amount = round(random.uniform(10, 5000), 2)
            cur.execute(
                "INSERT OR REPLACE INTO commitments(category_id, period_id, amount) VALUES (?, ?, ?);",
                (cat_id, period_id, amount),
            )


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Category '{name}' missing in DB even after seeding.")
    return row[0]


def seed_distractor_tables(cur: sqlite3.Cursor):
    # Populate fx_rates with some random historical FX data (irrelevant)
    for year in range(2015, 2025):
        for currency in ["EUR", "GBP", "JPY", "CAD"]:
            rate = round(random.uniform(0.5, 1.5), 4)
            cur.execute(
                "INSERT OR REPLACE INTO fx_rates(currency, year, rate) VALUES (?, ?, ?);",
                (currency, year, rate),
            )

    # Populate company_meta with random key/values
    cur.executemany(
        "INSERT OR REPLACE INTO company_meta(key, value) VALUES (?, ?);",
        [
            ("generator_version", "augmented_v1"),
            ("generated_at", datetime.utcnow().isoformat()),
            ("dummy_flag", "42"),
        ],
    )

################################################################################
# Main entry point
################################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be saved",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()
        seed_periods(cur)
        seed_categories_and_commitments(cur)
        seed_distractor_tables(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
