import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""synthetic_db_generator_augmented.py

Builds a *richer* SQLite database than the initial generator.  The schema now
normalises the categorical dimensions (category, fiscal year) and stores both
underlying quarter-million values *and* their publicly reported rounded
counterparts.  Additional noise rows are included so that an agent must pick
out the correct record.
"""

# ---------------------------------------------------------------------------
# Synthetic source data (a superset of what is strictly required)
# ---------------------------------------------------------------------------

CATEGORIES: List[str] = [
    "commercial",
    "consumer",
    "commercial real estate",
    "other",
    # Distractor categories – not referenced in the target question.
    "energy",
    "telecommunications",
    "technology",
]

YEARS: List[int] = [2005, 2006, 2007, 2008, 2009]

# Core facts that ultimately lead to the answer.  Amounts expressed in *reported*
# whole-million terms exactly as they appear in the disclosure.
REPORTED_COMMITMENTS: List[Tuple[str, int, float]] = [
    ("commercial", 2007, 39171.0),
    ("consumer", 2007, 10875.0),
    ("commercial real estate", 2007, 2734.0),
    ("other", 2007, 567.0),

    ("commercial", 2006, 31009.0),
    ("consumer", 2006, 10495.0),
    ("commercial real estate", 2006, 2752.0),
    ("other", 2006, 579.0),
]

# Fabricated, irrelevant observations to mislead naïve agents.  The values are
# entirely fictional.
DISTRACTOR_COMMITMENTS: List[Tuple[str, int, float]] = [
    ("energy", 2007, 8000.0),
    ("telecommunications", 2007, 6200.0),
    ("technology", 2007, 4500.0),
    ("consumer", 2008, 11210.0),
    ("commercial", 2008, 39900.0),
    ("energy", 2008, 7800.0),
    ("technology", 2006, 4300.0),
]

# Combine the two sets of rows so that later logic can iterate once.
ALL_REPORTED_ROWS = REPORTED_COMMITMENTS + DISTRACTOR_COMMITMENTS


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

CREATE_STMTS = [
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS fiscal_years (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL UNIQUE,
        disclosure_rounding TEXT DEFAULT 'nearest million'
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS commitment_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        year_id INTEGER NOT NULL,
        amount_millions_real REAL NOT NULL,
        amount_millions_reported REAL NOT NULL,
        currency TEXT DEFAULT 'USDm',
        notes TEXT,
        UNIQUE(category_id, year_id),
        FOREIGN KEY(category_id) REFERENCES categories(id),
        FOREIGN KEY(year_id) REFERENCES fiscal_years(id)
    );
    """,
]


def _snap_down_to_quarter(value: float) -> float:
    """Return the largest multiple of 0.25 ≤ *value* (helper for underlying amounts)."""
    return int(value * 4) / 4.0  # floor to quarter-million increment


# ---------------------------------------------------------------------------
# Population helpers
# ---------------------------------------------------------------------------

def populate_reference_tables(cur: sqlite3.Cursor):
    """Insert rows into *categories* and *fiscal_years* reference tables."""
    cur.executemany("INSERT OR IGNORE INTO categories (name) VALUES (?)", [(c,) for c in CATEGORIES])
    cur.executemany("INSERT OR IGNORE INTO fiscal_years (year) VALUES (?)", [(y,) for y in YEARS])


def get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    (row,) = cur.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()
    return row


def get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    (row,) = cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (year,)).fetchone()
    return row


def populate_commitments(cur: sqlite3.Cursor):
    """Populate *commitment_entries* with both real and reported values."""
    for category, year, reported_value in ALL_REPORTED_ROWS:
        category_id = get_category_id(cur, category)
        year_id = get_year_id(cur, year)
        real_value = _snap_down_to_quarter(reported_value)  # deterministic derivation
        cur.execute(
            """
            INSERT OR REPLACE INTO commitment_entries (
                category_id, year_id, amount_millions_real, amount_millions_reported
            ) VALUES (?, ?, ?, ?)
            """,
            (category_id, year_id, real_value, reported_value),
        )


# ---------------------------------------------------------------------------
# Generation entry-point
# ---------------------------------------------------------------------------

def generate_db(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Schema
        for stmt in CREATE_STMTS:
            cur.execute(stmt)
        # Data
        populate_reference_tables(cur)
        populate_commitments(cur)
        conn.commit()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite file to create / overwrite.")
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_db(db_path)
    print(f"Augmented synthetic database written to {db_path.resolve()}")


if __name__ == "__main__":
    main()
