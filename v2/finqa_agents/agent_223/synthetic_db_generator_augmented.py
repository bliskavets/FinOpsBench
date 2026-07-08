import argparse
import os
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the initial version.  The
schema is deliberately broken into several linked tables so that answering the
question requires at least one JOIN and some filtering logic.

Schema
======
1. categories
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    name            TEXT NOT NULL UNIQUE               -- e.g. "Fuel Costs"

2. revenue_factors
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    factor_name     TEXT NOT NULL UNIQUE               -- e.g. "Electric fuel cost recovery revenues"
    category_id     INTEGER NOT NULL REFERENCES categories(id)

3. factor_amounts
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    factor_id       INTEGER NOT NULL REFERENCES revenue_factors(id)
    period          TEXT NOT NULL                      -- arbitrary label, e.g. "2010-2011"
    direction       TEXT CHECK(direction IN ('increase', 'decrease')) NOT NULL
    amount_million  REAL                               -- can be NULL when figure not disclosed

Rationale
---------
Splitting the data makes the path to the final answer longer:
    category -> factor -> amount (+ direction filtering)
We also inject additional *noise* rows (other periods, opposing directions,
and irrelevant factors) so that an agent that does not think carefully may end
up summing the wrong numbers.
"""

# ---------------------------------------------------------------------------
# Synthetic data to be inserted
# ---------------------------------------------------------------------------
CATEGORIES: List[str] = [
    "Fuel Costs",
    "Gas Revenues",
    "Regulatory",
    "Wholesale",
]

# (factor_name, category_name)
FACTORS: List[Tuple[str, str]] = [
    ("Electric fuel cost recovery revenues", "Fuel Costs"),
    ("Gross gas revenues", "Gas Revenues"),
    ("Formula rate plan adjustments", "Regulatory"),
    ("Gross wholesale revenue", "Wholesale"),          # an *increase* that offsets decreases
    ("Ancillary services", "Wholesale"),               # entirely irrelevant noise
]

# (factor_name, period, direction, amount)
FACTOR_AMOUNTS: List[Tuple[str, str, str, float]] = [
    # The two numeric decreases that matter for the answer
    ("Electric fuel cost recovery revenues", "2010-2011", "decrease", 16.2),
    ("Gross gas revenues", "2010-2011", "decrease", 15.4),

    # Non-numeric decrease (NULL amount)
    ("Formula rate plan adjustments", "2010-2011", "decrease", None),

    # Offsetting increase (should be ignored by correct logic)
    ("Gross wholesale revenue", "2010-2011", "increase", 10.8),

    # Noise rows – other periods
    ("Electric fuel cost recovery revenues", "2008-2009", "increase", 8.3),
    ("Gross gas revenues", "2008-2009", "decrease", 5.0),

    # Completely irrelevant factor with random numbers (both directions)
    ("Ancillary services", "2010-2011", "increase", 3.2),
    ("Ancillary services", "2010-2011", "decrease", 1.1),
]


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    """Create (or overwrite) the SQLite database containing the augmented schema."""

    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove old db for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        CREATE TABLE categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        );

        CREATE TABLE revenue_factors (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            factor_name  TEXT NOT NULL UNIQUE,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE factor_amounts (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            factor_id      INTEGER NOT NULL,
            period         TEXT NOT NULL,
            direction      TEXT CHECK(direction IN ('increase', 'decrease')) NOT NULL,
            amount_million REAL,
            FOREIGN KEY (factor_id) REFERENCES revenue_factors(id)
        );
        """
    )

    # Insert categories and keep a mapping name -> id
    cat_id_map = {}
    for cat in CATEGORIES:
        cur.execute("INSERT INTO categories (name) VALUES (?)", (cat,))
        cat_id_map[cat] = cur.lastrowid

    # Insert factors and keep mapping factor name -> id
    factor_id_map = {}
    for factor_name, cat_name in FACTORS:
        category_id = cat_id_map[cat_name]
        cur.execute(
            "INSERT INTO revenue_factors (factor_name, category_id) VALUES (?, ?)",
            (factor_name, category_id),
        )
        factor_id_map[factor_name] = cur.lastrowid

    # Insert factor amounts
    for factor_name, period, direction, amount in FACTOR_AMOUNTS:
        factor_id = factor_id_map[factor_name]
        cur.execute(
            "INSERT INTO factor_amounts (factor_id, period, direction, amount_million) VALUES (?, ?, ?, ?)",
            (factor_id, period, direction, amount),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
