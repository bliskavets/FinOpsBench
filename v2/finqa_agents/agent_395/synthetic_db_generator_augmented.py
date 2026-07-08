import argparse
import sqlite3
import random

# -----------------------------------------------------------------------------
# Synthetic (Augmented) Finance DB Generator
# -----------------------------------------------------------------------------
# The goal of this *augmented* version is to turn the previously very-simple
# single-table schema into something that requires multi-table joins and that
# contains a significant amount of distracting / irrelevant data – while still
# keeping the true answer reachable.
#
# New design choices:
#   • Normalised schema (years, revenue_types, revenues).
#   • Additional tables (segments, segment_revenues) that are *not* needed for
#     the target question but mimic real-life complexity.
#   • Extra revenue types and years so that agents cannot rely on fetching the
#     “first” or “only” row.
# -----------------------------------------------------------------------------


###############################################################################
# Constants – truthful core figures (extracted from the scenario’s table)
###############################################################################
TRUE_VALUES = {
    2013: {
        "intersegment_sales": 178.0,
        "total_sales": 7284.0,
        "third_party_sales": 7106.0,
    },
    2014: {
        "intersegment_sales": 185.0,
        "total_sales": 7536.0,
        "third_party_sales": 7351.0,
    },
    2015: {
        "intersegment_sales": 125.0,
        "total_sales": 6363.0,
        "third_party_sales": 6238.0,
    },
}

# Additional (noise) revenue types and years
NOISE_REVENUE_TYPES = [
    "consulting_income",
    "interest_income",
    "foreign_exchange_gain",
    "licensing_fees",
]

YEARS_EXTRA = [2012, 2016]

###############################################################################
# Helper functions
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented database."""

    cur.executescript(
        """
        -- Reference table for fiscal years
        CREATE TABLE IF NOT EXISTS years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        -- Master list of revenue categories (type)
        CREATE TABLE IF NOT EXISTS revenue_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        -- Normalised revenues table (one row per year & revenue_type)
        CREATE TABLE IF NOT EXISTS revenues (
            year_id INTEGER NOT NULL,
            revenue_type_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year_id, revenue_type_id),
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (revenue_type_id) REFERENCES revenue_types(id)
        );

        -- Extra tables for additional complexity (NOT used for answer)
        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS segment_revenues (
            segment_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            revenue REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (year_id) REFERENCES years(id),
            PRIMARY KEY (segment_id, year_id)
        );
        """
    )


def seed_reference_tables(cur: sqlite3.Cursor):
    """Insert rows into reference tables (years / revenue_types / segments)."""

    # Years (TRUE + EXTRA)
    all_years = sorted({*TRUE_VALUES.keys(), *YEARS_EXTRA})
    cur.executemany(
        "INSERT OR IGNORE INTO years (year) VALUES (?);",
        [(y,) for y in all_years],
    )

    # Revenue types (TRUE + NOISE)
    revenue_type_names = set()
    for d in TRUE_VALUES.values():
        revenue_type_names.update(d.keys())
    revenue_type_names.update(NOISE_REVENUE_TYPES)

    cur.executemany(
        "INSERT OR IGNORE INTO revenue_types (name) VALUES (?);",
        [(name,) for name in sorted(revenue_type_names)],
    )

    # Segments (purely for distraction)
    segments = [
        "Primary Metals",
        "Global Rolled Products",
        "Energy",
        "Corporate / Other",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO segments (segment_name) VALUES (?);",
        [(s,) for s in segments],
    )


def get_id(cur: sqlite3.Cursor, table: str, key_field: str, key_value):
    """Return *id* from *table* where *key_field* == *key_value*."""
    cur.execute(
        f"SELECT id FROM {table} WHERE {key_field} = ?;",
        (key_value,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value '{key_value}' not found in {table}.{key_field}")
    return row[0]


def seed_revenues(cur: sqlite3.Cursor):
    """Populate the revenues table with both truthful and noisy data."""

    # Insert true revenue amounts
    for yr, metrics in TRUE_VALUES.items():
        year_id = get_id(cur, "years", "year", yr)
        for metric_name, amount in metrics.items():
            rev_type_id = get_id(cur, "revenue_types", "name", metric_name)
            cur.execute(
                "INSERT OR REPLACE INTO revenues (year_id, revenue_type_id, amount)"
                " VALUES (?, ?, ?);",
                (year_id, rev_type_id, amount),
            )

    # Insert noise figures for extra years and extra revenue types
    rng = random.Random(42)  # deterministic
    for yr in YEARS_EXTRA:
        year_id = get_id(cur, "years", "year", yr)
        for rev_type in NOISE_REVENUE_TYPES:
            rev_type_id = get_id(cur, "revenue_types", "name", rev_type)
            fake_amount = rng.uniform(50.0, 500.0) * 10  # some arbitrary number
            cur.execute(
                "INSERT OR REPLACE INTO revenues (year_id, revenue_type_id, amount)"
                " VALUES (?, ?, ?);",
                (year_id, rev_type_id, fake_amount),
            )

    # Also add noise metrics for the true years
    for yr in TRUE_VALUES.keys():
        year_id = get_id(cur, "years", "year", yr)
        for rev_type in NOISE_REVENUE_TYPES:
            rev_type_id = get_id(cur, "revenue_types", "name", rev_type)
            fake_amount = rng.uniform(60.0, 600.0) * 10
            cur.execute(
                "INSERT OR REPLACE INTO revenues (year_id, revenue_type_id, amount)"
                " VALUES (?, ?, ?);",
                (year_id, rev_type_id, fake_amount),
            )


def seed_segment_revenues(cur: sqlite3.Cursor):
    """Populate segment_revenues with arbitrary data (irrelevant for answer)."""
    rng = random.Random(99)

    # Fetch all segments and years
    cur.execute("SELECT id FROM segments;")
    segment_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM years;")
    year_ids = [row[0] for row in cur.fetchall()]

    for seg_id in segment_ids:
        for yr_id in year_ids:
            cur.execute(
                "INSERT OR REPLACE INTO segment_revenues (segment_id, year_id, revenue)"
                " VALUES (?, ?, ?);",
                (seg_id, yr_id, rng.uniform(100.0, 900.0) * 10),
            )


def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop everything to make the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS segment_revenues;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS revenues;
        DROP TABLE IF EXISTS revenue_types;
        DROP TABLE IF EXISTS years;
        """
    )

    # Schema + seeding
    create_schema(cur)
    seed_reference_tables(cur)
    seed_revenues(cur)
    seed_segment_revenues(cur)

    conn.commit()
    conn.close()


###############################################################################
# CLI Entrypoint
###############################################################################

def cli():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database (SQLite).",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database file.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    cli()
