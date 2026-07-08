"""Synthetic database generator (augmented version)

This script builds a richer SQLite database than the minimal version used in
step-2.  Several dimensions and unrelated facts are introduced so that an
LLM agent must perform additional hops (look-ups, filtering, unit conversion)
in order to obtain the two figures required by the final task.

Schema overview (star-like):

1. dim_year
   + year_id INTEGER PRIMARY KEY
   + calendar_year INTEGER  – four-digit year (e.g., 2014)
   + description TEXT        – free-form text (noise)

2. dim_reserve_type
   + reserve_type_id INTEGER PRIMARY KEY
   + category TEXT           – e.g., "specific", "general", "economic"
   + description TEXT        – explanatory text (noise)

3. fact_reserves
   + year_id INTEGER            → FK dim_year(year_id)
   + reserve_type_id INTEGER    → FK dim_reserve_type(reserve_type_id)
   + amount_million REAL        – amount expressed in *millions* of USD
   + PRIMARY KEY(year_id, reserve_type_id)
   (Amounts are deliberately stored in millions so that an agent must later
    convert them to billions.)

4. dim_unit_conversion (utility table – not strictly needed but adds another
   potential distractor path):
   + unit TEXT PRIMARY KEY       – e.g., "million", "billion"
   + factor_to_billion REAL      – multiplier to obtain billions

Additional noise tables & rows can be added in future iterations without
breaking existing tools as long as the foreign-key relationships above remain
valid.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# SQL DDL
###############################################################################

DDL_STATEMENTS = [
    # Year dimension
    """
    CREATE TABLE IF NOT EXISTS dim_year (
        year_id       INTEGER PRIMARY KEY,
        calendar_year INTEGER UNIQUE NOT NULL,
        description   TEXT
    );
    """,
    # Reserve-type dimension
    """
    CREATE TABLE IF NOT EXISTS dim_reserve_type (
        reserve_type_id INTEGER PRIMARY KEY,
        category        TEXT UNIQUE NOT NULL,
        description     TEXT
    );
    """,
    # Fact table for reserve amounts (stored in millions)
    """
    CREATE TABLE IF NOT EXISTS fact_reserves (
        year_id         INTEGER NOT NULL,
        reserve_type_id INTEGER NOT NULL,
        amount_million  REAL    NOT NULL,
        PRIMARY KEY (year_id, reserve_type_id),
        FOREIGN KEY (year_id)         REFERENCES dim_year(year_id),
        FOREIGN KEY (reserve_type_id) REFERENCES dim_reserve_type(reserve_type_id)
    );
    """,
    # Optional table for unit conversions
    """
    CREATE TABLE IF NOT EXISTS dim_unit_conversion (
        unit TEXT PRIMARY KEY,
        factor_to_billion REAL NOT NULL
    );
    """,
]

###############################################################################
# Seed data
###############################################################################

# Years we care about plus some distractors
YEARS = [
    (1, 2012, "Year of early post-recession adjustments."),
    (2, 2013, "Pre-regulatory change baseline."),
    (3, 2014, "Stress-test cycle A."),
    (4, 2015, "Stress-test cycle B."),
]

# Reserve categories – only one is relevant to the task but others act as noise
RESERVE_TYPES = [
    (1, "specific", "Specific reserves on identified troubled debt restructurings."),
    (2, "general",  "General reserves for performing loans."),
    (3, "economic", "Macro-economic overlay reserves."),
]

# Fact records – amounts deliberately stored in *millions*
FACT_RESERVES = [
    # year_id, reserve_type_id, amount_million
    (1, 1, 420.0),  # 2012 specific reserves – distractor
    (2, 1, 500.0),  # 2013 specific reserves (0.5 billion)
    (3, 1, 400.0),  # 2014 specific reserves (0.4 billion)
    (4, 1, 390.0),  # 2015 specific reserves – distractor
    # General reserves (noise)
    (2, 2, 2100.0),
    (3, 2, 2200.0),
    (4, 2, 2300.0),
    # Economic reserves (noise)
    (2, 3, 150.0),
    (3, 3, 175.0),
]

# Unit conversion table so an agent may convert "million" → billions
UNIT_CONVERSIONS = [
    ("million", 0.001),
    ("billion", 1.0),
]

###############################################################################
# Build helpers
###############################################################################

def build_database(db_path: Path) -> None:
    """Create and populate the augmented SQLite database."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()

        # Enable FK enforcement
        cur.execute("PRAGMA foreign_keys = ON;")

        # DDL
        for ddl in DDL_STATEMENTS:
            cur.execute(ddl)

        # Insert dimension data
        cur.executemany(
            "INSERT OR REPLACE INTO dim_year (year_id, calendar_year, description) VALUES (?, ?, ?);",
            YEARS,
        )
        cur.executemany(
            "INSERT OR REPLACE INTO dim_reserve_type (reserve_type_id, category, description) VALUES (?, ?, ?);",
            RESERVE_TYPES,
        )

        # Fact data
        cur.executemany(
            "INSERT OR REPLACE INTO fact_reserves (year_id, reserve_type_id, amount_million) VALUES (?, ?, ?);",
            FACT_RESERVES,
        )

        # Unit conversions
        cur.executemany(
            "INSERT OR REPLACE INTO dim_unit_conversion (unit, factor_to_billion) VALUES (?, ?);",
            UNIT_CONVERSIONS,
        )

        conn.commit()
    finally:
        conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the augmented SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
