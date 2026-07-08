import argparse
import sqlite3
from pathlib import Path
import random

"""
This *augmented* database generator inflates the simple schema created in the
baseline version (synthetic_db_generator.py) into several related tables and
adds a sizeable amount of synthetic, distracting data.  
The correct answer is still reachable – the rows that matter are preserved –
but they are now stored indirectly through foreign-key relationships.

Schema
------
1. years
    year INTEGER PRIMARY KEY             -- 2009, 2010, 2011, ...
    description TEXT                     -- e.g. "Fiscal year 2011"

2. categories
    id   INTEGER PRIMARY KEY AUTOINCREMENT
    name TEXT UNIQUE NOT NULL            -- e.g. "interest and dividend income"
    section TEXT                         -- e.g. "Other Income & Expense"

3. financial_records
    id           INTEGER PRIMARY KEY AUTOINCREMENT
    category_id  INTEGER NOT NULL REFERENCES categories(id)
    year         INTEGER NOT NULL REFERENCES years(year)
    amount       REAL NOT NULL
    currency     TEXT NOT NULL DEFAULT 'USD'
    note         TEXT                     -- optional human readable blurb

4. metadata   (PURE NOISE)
    key TEXT PRIMARY KEY
    value TEXT

The *metadata* table contains irrelevant information whose purpose is to add
clutter. The augmented tools will not use it, but an exploring agent could be
attracted to it.

Extra noise rows are also inserted into categories and financial_records so
that the relevant facts are hidden among many other choices.
"""

def create_augmented_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # (Re)create the database from scratch every time so the script is deterministic
    if Path(db_path).exists():
        Path(db_path).unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # --- Create tables ----------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            year        INTEGER PRIMARY KEY,
            description TEXT
        );

        CREATE TABLE categories (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            section  TEXT
        );

        CREATE TABLE financial_records (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL REFERENCES categories(id),
            year        INTEGER NOT NULL REFERENCES years(year),
            amount      REAL NOT NULL,
            currency    TEXT NOT NULL DEFAULT 'USD',
            note        TEXT
        );

        CREATE TABLE metadata (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )

    # --- Populate years table --------------------------------------------
    fiscal_years = [2008, 2009, 2010, 2011, 2012]
    cur.executemany(
        "INSERT INTO years (year, description) VALUES (?, ?);",
        [(y, f"Fiscal year {y}") for y in fiscal_years],
    )

    # --- Populate categories table ---------------------------------------
    # Core categories (needed for the answer)
    core_categories = [
        ("interest and dividend income", "Other Income & Expense"),
        ("total other income and expense", "Other Income & Expense"),
        ("other expense net", "Other Income & Expense"),
    ]

    # Distractor categories
    noise_categories = [
        ("revenue", "P&L"),
        ("cost of goods sold", "P&L"),
        ("gross profit", "P&L"),
        ("research and development", "Operating Expenses"),
        ("selling general and administrative", "Operating Expenses"),
        ("operating income", "P&L"),
        ("income tax expense", "Taxes"),
        ("net income", "P&L"),
    ]

    for name, section in core_categories + noise_categories:
        cur.execute(
            "INSERT INTO categories (name, section) VALUES (?, ?);",
            (name, section),
        )

    # Helper to look up category id quickly
    def cat_id(cat_name: str) -> int:
        row = cur.execute(
            "SELECT id FROM categories WHERE name = ?;", (cat_name,)
        ).fetchone()
        return row[0]

    # --- Insert financial records ----------------------------------------
    # Relevant rows for 2009-2011 as per original problem
    relevant_data = [
        ("interest and dividend income", 2011, 519),
        ("interest and dividend income", 2010, 311),
        ("interest and dividend income", 2009, 407),
        ("total other income and expense", 2011, 415),
        ("total other income and expense", 2010, 155),
        ("total other income and expense", 2009, 326),
        ("other expense net", 2011, -104),
        ("other expense net", 2010, -156),
        ("other expense net", 2009, -81),
    ]

    for cat, yr, amt in relevant_data:
        cur.execute(
            """
            INSERT INTO financial_records (category_id, year, amount, note)
            VALUES (?, ?, ?, ?);
            """,
            (cat_id(cat), yr, amt, "seed (relevant)"),
        )

    # Insert a lot of random noise rows across years 2008-2012 for the noise categories
    random.seed(42)  # deterministic noise
    for _ in range(300):
        cat_name, _section = random.choice(noise_categories)
        yr = random.choice(fiscal_years)
        # Amounts between -10,000 and 50,000 for variety
        amt = round(random.uniform(-10000, 50000), 2)
        cur.execute(
            "INSERT INTO financial_records (category_id, year, amount) VALUES (?, ?, ?);",
            (cat_id(cat_name), yr, amt),
        )

    # --- Populate metadata (pure distraction) ----------------------------
    dummy_meta = {
        "generator": "synthetic_db_generator_augmented",
        "version": "1.0",
        "source": "random_synthetic",
        "notes": "Contains irrelevant financial noise to challenge agents."
    }
    cur.executemany(
        "INSERT INTO metadata (key, value) VALUES (?, ?);",
        list(dummy_meta.items()),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
