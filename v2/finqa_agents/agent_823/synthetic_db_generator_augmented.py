import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
Re-generate a *richer* SQLite data-set than the minimal version **from scratch**.
Previously, running this generator on top of an existing database produced a
schema-mismatch error (old `TrendRates` table lacked the new `year_id` column).
The fix is very simple:
    1. If the target DB file already exists, delete it so that we always start
       with a clean slate.
    2. Build the new, normalised schema from scratch.
This guarantees idempotency and eliminates the `sqlite3.OperationalError` that
was raised earlier.

The schema, seed logic and intent are unchanged from the prior draft – only the
*robustness* has been improved.
"""

def build_schema(cur):
    """Create all tables required by the *augmented* scenario.

    Prior to creation we issue `DROP TABLE IF EXISTS` statements for any tables
    we manage in order to remain idempotent if this function is called multiple
    times within the same connection (e.g. during tests).
    """

    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- allow drops irrespective of relations

        DROP TABLE IF EXISTS TrendRates;
        DROP TABLE IF EXISTS Years;
        DROP TABLE IF EXISTS RateCategories;
        DROP TABLE IF EXISTS Plans;
        DROP TABLE IF EXISTS MacroeconomicIndicators;

        PRAGMA foreign_keys = ON;

        CREATE TABLE Years(
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE RateCategories(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    UNIQUE NOT NULL
        );

        CREATE TABLE Plans(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    UNIQUE NOT NULL
        );

        CREATE TABLE TrendRates(
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            plan_id     INTEGER NOT NULL,
            value       REAL    NOT NULL,
            FOREIGN KEY(year_id)     REFERENCES Years(id),
            FOREIGN KEY(category_id) REFERENCES RateCategories(id),
            FOREIGN KEY(plan_id)     REFERENCES Plans(id)
        );

        CREATE TABLE MacroeconomicIndicators(
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id   INTEGER NOT NULL,
            indicator TEXT    NOT NULL,
            value     REAL    NOT NULL,
            FOREIGN KEY(year_id) REFERENCES Years(id)
        );
        """
    )


def seed_reference_tables(cur):
    # Populate Years (2014-2020 inclusive)
    for yr in range(2014, 2021):
        cur.execute("INSERT INTO Years(calendar_year) VALUES (?);", (yr,))

    # RateCategories
    categories = [
        "next_year",
        "ultimate",
        "ultimate_reach_year",
        "dental_next_year",   # decoys
        "vision_next_year",   # decoys
    ]
    for cat in categories:
        cur.execute("INSERT INTO RateCategories(name) VALUES (?);", (cat,))

    # Plans
    plans = [
        "U.S. Retiree",  # relevant plan
        "International",  # noise
        "Active Employees",  # more noise
    ]
    for pl in plans:
        cur.execute("INSERT INTO Plans(name) VALUES (?);", (pl,))


def get_id(cur, table: str, key_col: str, key_val):
    cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?;", (key_val,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Lookup failed in {table} for value {key_val!r}")
    return int(row[0])


def seed_trend_rates(cur):
    """Insert both relevant and distractor rows into *TrendRates*."""
    # IDs
    plan_us_retiree = get_id(cur, "Plans", "name", "U.S. Retiree")
    plan_intl       = get_id(cur, "Plans", "name", "International")

    cat_next_year        = get_id(cur, "RateCategories", "name", "next_year")
    cat_ultimate         = get_id(cur, "RateCategories", "name", "ultimate")
    cat_ultimate_reach   = get_id(cur, "RateCategories", "name", "ultimate_reach_year")

    # Core data necessary for the final answer
    core_rows = [
        (2016, cat_next_year,        plan_us_retiree, 6.75),
        (2017, cat_next_year,        plan_us_retiree, 7.50),
    ]

    # Additional but non-essential rows (still for U.S. Retiree)
    extra_us_rows = [
        (2014, cat_next_year,        plan_us_retiree, 7.25),
        (2015, cat_next_year,        plan_us_retiree, 7.00),
        (2016, cat_ultimate,         plan_us_retiree, 5.00),
        (2017, cat_ultimate,         plan_us_retiree, 5.00),
        (2016, cat_ultimate_reach,   plan_us_retiree, 2024),
        (2017, cat_ultimate_reach,   plan_us_retiree, 2028),
    ]

    # Insert core & extra rows
    for yr, cat_id, plan_id, val in core_rows + extra_us_rows:
        yid = get_id(cur, "Years", "calendar_year", yr)
        cur.execute(
            "INSERT INTO TrendRates(year_id, category_id, plan_id, value) VALUES (?, ?, ?, ?);",
            (yid, cat_id, plan_id, val),
        )

    # Distractor data for the International plan
    random.seed(42)
    for yr in range(2014, 2021):
        yid = get_id(cur, "Years", "calendar_year", yr)
        val = round(random.uniform(5.0, 10.0), 2)
        cur.execute(
            "INSERT INTO TrendRates(year_id, category_id, plan_id, value) VALUES (?, ?, ?, ?);",
            (yid, cat_next_year, plan_intl, val),
        )

    # Populate the noisy MacroeconomicIndicators table
    indicators = ["CPI", "GDP_GROWTH", "UNEMPLOYMENT"]
    for yr in range(2014, 2021):
        yid = get_id(cur, "Years", "calendar_year", yr)
        for ind in indicators:
            val = round(random.uniform(-2.0, 8.0), 2)
            cur.execute(
                "INSERT INTO MacroeconomicIndicators(year_id, indicator, value) VALUES (?, ?, ?);",
                (yid, ind, val),
            )


def generate_database(db_path: Path):
    """Create a fresh augmented database at *db_path*."""
    # Ensure we always start from a clean state to avoid schema mismatch.
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    seed_reference_tables(cur)
    seed_trend_rates(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
